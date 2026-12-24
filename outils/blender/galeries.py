"""Les galeries et les regards du dessous d'Angers (le tracé : outils/dessous/reseau.py ; les salles : souterrains.py).

Une galerie est un profil que l'on fait glisser le long de son tracé, par tronçons d'une cinquantaine de mètres : un tronçon
est cuit avec ses voisins (« fantome »), pour que la lumière passe d'un morceau à l'autre sans couture. Le repère d'un point de
la galerie : x vers l'avant, y vers le haut, z vers la droite."""
import math
import os
import sys

import numpy as np

from atelier import *  # noqa: F401,F403
from atelier import _unit, _grille
from meubles import *  # noqa: F401,F403

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dessous"))
import reseau  # noqa: E402

# Les matières propres au dessous, à la suite de celles de l'atelier (shaders/dessous.gdshaderinc).
SCHISTE, VIEILLE_BRIQUE, FONTE, BETON, TERRE, EAU, GRILLE_JOUR, OPUS, TUFFEAU, LUEUR, ROUILLE, PLANCHE, VERDURE, RIVIERE, ETOILES, MOSAIQUE = range(29, 45)

C_TUFFEAU, C_TUFFEAU_OMBRE, C_BRIQUE, C_SCHISTE, C_FONTE, C_BETON, C_MOUSSE = 0xE6D9BC, 0xCDBE9E, 0xA85E45, 0x626B80, 0x4F6F70, 0xA9B0B4, 0x5C7F42
C_DALLE, C_BORDURE, C_CUNETTE, C_EAU = 0xA9A093, 0xCFC4AE, 0x6A6660, 0x3C6E70
CHAUD, VERT, FROID = 0xFFC277, 0xCFE8A8, 0xD8ECFF

TRONCON = 52.0
MARGE = 13.0
# L'exposition de tout le dessous : (jour, lampes). Réglée une fois sur la rue Toussaint, puis imposée à tous.
EXPOSITIONS = (18.0, 20.0)


class Ligne:
    """Le tracé d'une galerie, et de quoi se repérer dessus à une distance `t` de son début."""

    def __init__(self, nom, p, s, a):
        self.nom, self.p, self.s, self.long = nom, p, s, float(s[-1])
        self.sorte = a[3]
        self.demi, self.h1, self.h2, self.cunette, self.fond = reseau.SORTES[self.sorte]
        self.r0, self.r1 = reseau.porte(a[1])[3], reseau.porte(a[2])[3]
        self.descend = p[-1, 1] < p[0, 1]

    def ou(self, t):
        t = np.atleast_1d(np.asarray(t, float))
        return np.stack([np.interp(t, self.s, self.p[:, k]) for k in range(3)], -1)

    def vers(self, t):
        t = np.atleast_1d(np.asarray(t, float))
        d = self.ou(np.minimum(t + 0.35, self.long)) - self.ou(np.maximum(t - 0.35, 0.0))
        d[:, 1] = 0.0
        return _unit(d)

    def droite(self, t):
        d = self.vers(t)
        return np.stack([-d[:, 2], np.zeros(len(d)), d[:, 0]], -1)

    def repere(self, t):
        d, r = self.vers(t)[0], self.droite(t)[0]
        return self.ou(t)[0], np.stack([d, [0, 1, 0], r], 1)

    def virage(self, t):
        a, b = self.vers(max(t - 1.5, 0.0))[0], self.vers(min(t + 1.5, self.long))[0]
        return math.acos(np.clip(a @ b, -1, 1))

    def rangs(self, t0, t1, pas=None):
        """Où couper la galerie en travers : aux points du tracé, et au moins tous les `pas` mètres."""
        ts = [t0] + [float(x) for x in self.s if t0 + 0.2 < x < t1 - 0.2] + [t1]
        if pas:
            fin = [ts[0]]
            for a, b in zip(ts[:-1], ts[1:]):
                nb = max(1, int(math.ceil((b - a) / pas - 1e-6)))
                fin += [a + (b - a) * k / nb for k in range(1, nb + 1)]
            ts = fin
        return np.array(ts)


# --- Le hasard, toujours le même -------------------------------------------------------------------------------------------------

def bruit3(p):
    """Un bruit doux en trois dimensions, de -1 à 1 : le même d'un tronçon à l'autre, puisqu'il ne dépend que de la place."""
    p = np.asarray(p, float)
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    res = np.zeros(p.shape[:-1])
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                h = (i[..., 0] + a) * 374761393 + (i[..., 1] + b) * 668265263 + (i[..., 2] + c) * 2147483647
                h = (h ^ (h >> 13)) * 1274126177
                v = ((h ^ (h >> 16)) & 0xFFFF) / 32767.5 - 1.0
                res += v * (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
    return res


def graine_de(nom):
    return sum(ord(c) * (k + 3) for k, c in enumerate(nom)) % 997


# --- Faire glisser un profil ---------------------------------------------------------------------------------------------------------

def arc(demi, h1, h2, nb=12):
    """La voûte, d'un pied-droit à l'autre : une demi-ellipse."""
    return [(-demi * math.cos(math.pi * k / nb), h1 + (h2 - h1) * math.sin(math.pi * k / nb)) for k in range(nb + 1)]


def balayer(at, lig, t0, t1, profil, coul, style, v0=0.0, lisse=True, pas=None, bosses=None, dur=False, carte=True, envers=False, uv=None, sens=1.0):
    """Fait courir `profil` [(z, y), …] entre t0 et t1. Le profil tourne autour de l'axe dans le sens : mur de gauche en
    montant, voûte, mur de droite en descendant ; il regarde alors vers l'intérieur. `bosses` : (force, taille) du bruit.
    Une ligne qui a une `boucle` finit comme elle a commencé : ses bouts se posent l'un derrière l'autre sans que rien ne bâille."""
    prof = np.asarray(profil, float)
    if not lisse and len(prof) > 2:
        v = v0
        for a, b in zip(prof[:-1], prof[1:]):
            balayer(at, lig, t0, t1, [a, b], coul, style, v, True, pas, bosses, dur, carte, envers, uv, sens)
            v += float(np.hypot(*(b - a)))
        return
    ts = lig.rangs(t0, t1, pas)
    nr, nc = len(ts), len(prof)
    t = np.repeat(ts[:, None], nc, 1)
    # Contre le mur rond d'un regard, le premier rang épouse le cercle.
    if t0 <= 0.0 and lig.r0:
        debut = np.sqrt(np.maximum(lig.r0 ** 2 - prof[:, 0] ** 2, 0.0))
        t = np.maximum(t, debut[None, :])
        t[0] = debut
    if t1 >= lig.long and lig.r1:
        fin = lig.long - np.sqrt(np.maximum(lig.r1 ** 2 - prof[:, 0] ** 2, 0.0))
        t = np.minimum(t, fin[None, :])
        t[-1] = fin
    plat = t.ravel()
    o, d, r = lig.ou(plat).reshape(nr, nc, 3), lig.vers(plat).reshape(nr, nc, 3), lig.droite(plat).reshape(nr, nc, 3)
    haut = np.array([0.0, 1.0, 0.0])
    p = o + r * prof[None, :, :1] + haut * prof[None, :, 1:]
    dp = np.gradient(prof, axis=0) if nc > 2 else np.tile(prof[1] - prof[0], (2, 1))
    dans = np.stack([-dp[:, 1], dp[:, 0]], 1) * (1.0 if not envers else -1.0)          # la normale du profil, vers l'intérieur
    dans = -dans / np.linalg.norm(dans, axis=1, keepdims=True)
    n = r * dans[None, :, :1] + haut * dans[None, :, 1:]
    if bosses:
        force, taille = bosses
        relief = lambda q: 0.62 * bruit3(q / taille) + 0.38 * bruit3(q / (taille * 0.37) + 17.0)
        boucle = getattr(lig, "boucle", None)
        q = p if boucle is None else p - boucle
        b = relief(q)
        if boucle is not None:
            u = np.clip((t - lig.long) / 6.0 + 1.0, 0.0, 1.0)
            u = u * u * (3.0 - 2.0 * u)
            b = b * (1.0 - u) + relief(q - d * lig.long) * u
        p = p + n * (b * force)[..., None]
        dt, ds = np.gradient(p, axis=0), np.gradient(p, axis=1)
        m = _unit(np.cross(dt, ds))
        m = np.where((m * n).sum(-1, keepdims=True) < 0, -m, m)
        n = _unit(m * 0.8 + n * 0.2)
    long = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
    tri = _grille(nc - 1, nr - 1)
    q = p.reshape(-1, 3)
    a, b, c = q[tri[0]]
    nn = n.reshape(-1, 3)
    milieu = len(tri) // 2
    a, b, c = q[tri[milieu]]
    if np.cross(b - a, c - a) @ nn[tri[milieu][0]] < 0:
        tri = tri[:, ::-1]
    aire = np.linalg.norm(np.cross(q[tri[:, 1]] - q[tri[:, 0]], q[tri[:, 2]] - q[tri[:, 0]]), axis=1)
    tri = tri[aire > 1e-7]
    if uv is None:
        coord = np.stack([sens * t, np.broadcast_to(v0 + long, (nr, nc))], -1).reshape(-1, 2)
    else:
        coord = np.stack([sens * t, np.broadcast_to(np.asarray(uv, float), (nr, nc))], -1).reshape(-1, 2)
    etendue = float(ts[-1] - ts[0])
    place = np.stack([t - ts[0], np.broadcast_to(long, (nr, nc))], -1).reshape(-1, 2)
    place[:, 0] = np.clip(place[:, 0], 0, etendue)
    at.lot(q, nn, tri, coul, coord, style, (etendue, float(long[-1]), place) if carte else None)
    at.lots[-1]["dur"] = dur


def le_long(lig, t0, t1, pas, decale=0.0, bord=2.0):
    """Les endroits réguliers d'une galerie qui tombent dans ce tronçon ; jamais au ras d'un regard."""
    k0 = math.ceil((t0 - decale) / pas)
    res = []
    while k0 * pas + decale < t1:
        t = k0 * pas + decale
        if lig.r0 + bord < t < lig.long - lig.r1 - bord and t >= t0:
            res.append((k0, t))
        k0 += 1
    return res


def point(at, nom, ou, vers=(1, 0, 0)):
    """Un endroit que le jeu connaîtra par son nom : où se tient quelqu'un, où l'on trouve quelque chose."""
    if not at.fantome:
        b, o = at.repere
        q, d = b @ np.asarray(ou, float) + o, b @ np.asarray(vers, float)
        at.fiche.setdefault("points", {})[nom] = [round(float(k), 3) for k in (*q, math.atan2(d[0], d[2]))]


def en(at, lig, t):
    """Le repère de la galerie à cet endroit : x devant, y en haut, z à droite."""
    o, b = lig.repere(t)
    return at.ici(o, base=b)


# --- Ce qui pend aux murs ------------------------------------------------------------------------------------------------------------------

def hublot_mural(s, y, z, cote, coul=CHAUD, force=30.0, perso=0.85, portee=8.0):
    """La lampe des égoutiers : une coque de fonte, un verre dépoli, une cage. `cote` : +1 sur le mur de droite."""
    with s.ici((0, y, z), base=np.stack([[1, 0, 0], [0, 1, 0], [0, 0, 1]], 1)):
        c = -cote
        s.boite((0, 0, c * 0.03), (0.30, 0.20, 0.06), 0x3E4650, style=METAL, biseau=0.0)
        s.nappe(lambda a, b: np.array([0.125 * math.cos(a * math.tau) * math.sin(b * math.pi / 2), 0.080 * math.sin(a * math.tau) * math.sin(b * math.pi / 2), c * (0.06 + 0.10 * math.cos(b * math.pi / 2))]),
                12, 4, mele(coul, 0xFFFFFF, 0.45), LUMIERE, carte=False, envers=c > 0, ombre=False)
        for x in (-0.07, 0.0, 0.07):
            s.tube([(x, -0.09, c * 0.06), (x, -0.06, c * 0.155), (x, 0.06, c * 0.155), (x, 0.09, c * 0.06)], 0.006, 0x2A2F36, 4, METAL, bouts=False)
        s.lampe((0, -0.02, c * 0.34), force, coul, 0.06, perso=perso, portee=portee)


def torche_murale(s, y, z, cote, force=30.0):
    """Une torche dans son anneau de fer, un peu penchée. Personne n'a jamais su qui les allume."""
    c = -cote
    s.boite((0, y - 0.10, z + c * 0.02), (0.09, 0.26, 0.04), FER, style=METAL, biseau=0.0)
    s.tube([(0, y - 0.05, z + c * 0.03), (0, y - 0.05, z + c * 0.15)], 0.012, FER, 5, METAL)
    s.tube([(0, y - 0.34, z + c * 0.09), (0, y + 0.10, z + c * 0.20)], [0.018, 0.030], 0x6A4630, 7, BOIS)
    s.tour((0, y + 0.08, z + c * 0.195), [(0.030, 0.0), (0.050, 0.05), (0.046, 0.13), (0.020, 0.17), (0.0, 0.17)], 0x3A2C28, 9)
    s.flamme((0, y + 0.22, z + c * 0.20), 0.17)
    s.lampe((0, y + 0.34, z + c * 0.30), force, 0xFFB061, 0.07, perso=0.95, portee=8.0)


def plaque(s, texte, x, y, z, cote, taille=1.0):
    """Une plaque de rue émaillée, comme dehors : on est exactement dessous."""
    l = (0.30 + 0.062 * len(texte)) * taille
    c = -cote
    with s.ici((x, y, z + c * 0.03), base=np.stack([[c, 0, 0], [0, 1, 0], [0, 0, c]], 1)):
        s.boite((0, 0, 0), (l, 0.30 * taille, 0.03), 0x2E8B68, biseau=0.004, sans="z")
        s.boite((0, 0, 0.010), (l - 0.05, 0.25 * taille, 0.02), 0x2A4F9A, biseau=0.003, sans="z")
        s.ecriteau(texte.upper(), (0, 0, 0.024), 0.0, int(46 * taille), 0xFFFFFF)


def entre_murs(lig, t0, t1, z):
    """Le bout de tronçon qui est vraiment dans la galerie, à cet écart de l'axe : pas ce qui dépasse dans le regard."""
    a = max(t0, math.sqrt(max(lig.r0 ** 2 - z * z, 0.0)) + 0.12) if lig.r0 else t0
    b = min(t1, lig.long - math.sqrt(max(lig.r1 ** 2 - z * z, 0.0)) - 0.12) if lig.r1 else t1
    return a, b


def rentrer(lig, ts, p, t0, t1, z, l=0.42):
    """Près d'un regard, un tuyau ou un câble fait un coude et rentre dans le mur."""
    dehors = lambda t: lig.droite(t)[0] * math.copysign(l, z)
    p = list(p)
    if ts[0] > t0 + 1e-6:
        p = [p[0] + dehors(ts[0])] + p
    if ts[-1] < t1 - 1e-6:
        p = p + [p[-1] + dehors(ts[-1])]
    return np.array(p)


def anneaux_de_cable(at, lig, t0, t1, z, y, coul, rayon=0.017, pas=2.4, fleche=0.05):
    """Un câble tenu tous les deux pas et demi, qui mollit entre deux crochets."""
    d0, d1 = t0, t1
    t0, t1 = entre_murs(lig, t0, t1, z)
    ts = []
    k = math.floor(t0 / pas)
    pts, bas = [], []
    while k * pas <= t1 + pas:
        for u in (0.0, 0.25, 0.5, 0.75):
            t = (k + u) * pas
            if t0 - 1e-6 <= t <= t1 + 1e-6:
                ts.append(t)
                bas.append(fleche * 4 * u * (1 - u))
        k += 1
    if not ts:
        return
    if ts[0] > t0 + 0.05:
        ts, bas = [t0] + ts, [bas[0]] + bas
    if ts[-1] < t1 - 0.05:
        ts, bas = ts + [t1], bas + [bas[-1]]
    o, r = lig.ou(ts), lig.droite(ts)
    p = o + r * z + np.stack([np.zeros(len(ts)), y - np.array(bas), np.zeros(len(ts))], 1)
    at.tube(rentrer(lig, ts, p, d0, d1, z) if z else p, rayon, coul, 5, bouts=False)


def conduite(at, lig, t0, t1, z, y, rayon, coul, colliers=4.0, style=METAL, cote=1):
    """Un gros tuyau le long du mur, ses brides et ses consoles."""
    ts = lig.rangs(*entre_murs(lig, t0, t1, z), 3.0)
    at.tube(rentrer(lig, ts, lig.ou(ts) + lig.droite(ts) * z + np.array([0, y, 0]), t0, t1, z), rayon, coul, 10, style, bouts=False)
    for k, t in le_long(lig, t0, t1, colliers, colliers * 0.4, 0.5):
        with en(at, lig, t):
            for dx in (-0.035, 0.035):
                at.tube([(dx - 0.028, y, z), (dx + 0.028, y, z)], rayon * 1.38, fonce(coul, 0.10), 10, style)
            at.boite((0.0, y - rayon * 0.6, z + cote * rayon * 0.9), (0.05, rayon * 1.2, rayon * 1.3), 0x3A404A, style=METAL, biseau=0.0)


# --- Les galeries, sorte par sorte --------------------------------------------------------------------------------------------------------

def solide_de_galerie(at, lig, t0, t1):
    """Ce que l'on heurte : le sol, la cunette aux bords adoucis, les murs et la voûte. À part du décor, et tout simple."""
    d, h1, h2, c, f = lig.demi, lig.h1, lig.h2, lig.cunette, lig.fond
    if c > 0:
        bas = min(0.30, f)
        sol = [(-d - 0.05, 0.0), (-c - 0.02, 0.0), (-c + 0.36, -bas), (c - 0.36, -bas), (c + 0.02, 0.0), (d + 0.05, 0.0)]
    else:
        sol = [(-d - 0.05, 0.0), (0.0, 0.0), (d + 0.05, 0.0)]
    murs = [(-d, -0.1), (-d, h1)] + arc(d, h1, h2, 6)[1:-1] + [(d, h1), (d, -0.1)]
    if lig.sorte == "technique":
        murs = [(-d, -0.1), (-d, h1), (-d + 0.4, h2), (d - 0.4, h2), (d, h1), (d, -0.1)]
    for prof in (sol, murs):
        avant = len(at.lots)
        balayer(at, lig, t0, t1, prof, 0, UNI, carte=False)
        for l in at.lots[avant:]:
            if not at.fantome:
                at.sol.append(l["p"][l["t"]].reshape(-1, 3))
        del at.lots[avant:]
    if c > 0 and not at.fantome:
        rampe_de_rigole(at, lig, t0, t1, min(0.30, f))


def rampe_de_rigole(at, lig, t0, t1, bas):
    """Devant un regard, le fond de la cunette remonte sous l'eau : qui marche dedans en sort sans sauter."""
    a = next(k for k in reseau.ARETES if k[0] == lig.nom)
    for ou, sens in ((a[1], 1), (a[2], -1)):
        if "." in ou:
            continue
        r = reseau.NOEUDS[ou][3]
        t = [k if sens > 0 else lig.long - k for k in (r - 0.15, r + 1.5)]
        if not t0 - 0.01 <= t[1] <= t1 + 0.01:
            continue
        p = []
        for k, y in zip(t, (0.0, -bas)):
            m, d = lig.ou(k)[0], lig.droite(k)[0]
            p += [m + d * lig.cunette + [0, y, 0], m - d * lig.cunette + [0, y, 0]]
        o = at.repere[1]
        for f in ((0, 1, 2), (1, 3, 2), (0, 2, 1), (1, 2, 3)):       # des deux côtés : le sens de la galerie ne compte pas
            at.sol.append(np.array([p[k] for k in f]) + o)


def sol_a_trottoirs(at, lig, t0, t1, dalle=C_DALLE, bordure=C_BORDURE, cunette=C_CUNETTE, eau=C_EAU, niveau=-0.20):
    d, c, f = lig.demi, lig.cunette, lig.fond
    balayer(at, lig, t0, t1, [(-c - 0.16, 0.0), (-d, 0.0)], dalle, DALLES)
    balayer(at, lig, t0, t1, [(d, 0.0), (c + 0.16, 0.0)], dalle, DALLES)
    for m in (-1, 1):                                       # la bordure de pierre, un peu bombée
        q = [(m * (c + 0.17), -0.002), (m * (c + 0.13), 0.022), (m * (c + 0.03), 0.022), (m * c, -0.012), (m * c, -0.10)]
        balayer(at, lig, t0, t1, q if m > 0 else q[::-1], bordure, UNI, carte=True, lisse=True)
        q = [(m * c, -0.08), (m * (c - 0.06), -f)]
        balayer(at, lig, t0, t1, q if m > 0 else q[::-1], cunette, PIERRE)
    balayer(at, lig, t0, t1, [(c - 0.055, niveau), (0.0, niveau), (-c + 0.055, niveau)], eau, EAU, uv=[1.0, 0.0, -1.0], sens=1.0 if lig.descend else -1.0)


def pas_dehors(z):
    return -1 if z > 0 else 1


def collecteur(at, lig, t0, t1):
    """L'égout de 1900 : moellons en bas, un bandeau de tuffeau, la brique, et une voûte en brique cerclée de pierre."""
    d, h1, h2 = lig.demi, lig.h1, lig.h2
    g = graine_de(lig.nom)
    for m in (-1, 1):
        mur = lambda a, b: [(m * d, a), (m * d, b)] if m < 0 else [(m * d, b), (m * d, a)]
        balayer(at, lig, t0, t1, mur(0.0, 0.58), C_SCHISTE, SCHISTE, uv=[0.0, 0.58] if m < 0 else [0.58, 0.0])
        balayer(at, lig, t0, t1, mur(0.58, h1), C_BRIQUE, VIEILLE_BRIQUE, uv=[0.58, h1] if m < 0 else [h1, 0.58])
        for (y, e, h) in ((0.58, 0.035, 0.13), (h1 - 0.06, 0.06, 0.14)):
            q = [(m * d, y - h / 2 - e), (m * (d - e), y - h / 2), (m * (d - e), y + h / 2), (m * d, y + h / 2 + e * 0.5)]
            balayer(at, lig, t0, t1, q if m < 0 else q[::-1], C_TUFFEAU, TUFFEAU, lisse=False, uv=None, carte=True)
    balayer(at, lig, t0, t1, arc(d, h1, h2, 14), C_BRIQUE, VIEILLE_BRIQUE, v0=h1)
    sol_a_trottoirs(at, lig, t0, t1)
    # Les arcs de pierre, tous les huit mètres.
    for k, t in le_long(lig, t0, t1, 8.0, 4.0, 0.8):
        arc_de_pierre(at, lig, t)
    conduite(at, lig, t0, t1, -(d - 0.30), 1.86, 0.125, 0x3F86B4, 4.0, METAL, -1)
    for i, (z, y, coul) in enumerate(((d - 0.17, 1.83, 0x24262C), (d - 0.19, 1.93, 0x6B2F2A), (d - 0.23, 2.03, 0x24262C))):
        anneaux_de_cable(at, lig, t0, t1, z, y, coul, 0.016 + 0.004 * (i == 1), 2.4, 0.04 + 0.015 * i)
    for k, t in le_long(lig, t0, t1, 2.4, 0.0, 0.4):
        with en(at, lig, t):
            at.boite((0, 1.93, d - 0.11), (0.03, 0.30, 0.06), 0x3A404A, style=METAL, biseau=0.0)
    for k, t in le_long(lig, t0, t1, 24.0, 12.0 + g % 7, 3.0):
        m = 1 if k % 2 else -1
        with en(at, lig, t):
            hublot_mural(at, 2.32 if m > 0 else 2.38, m * d * math.sqrt(1 - ((2.32 - h1) / (h2 - h1)) ** 2), m, CHAUD, 34.0)
    # Les petites conduites des maisons, qui débouchent sur les trottoirs.
    for k, t in le_long(lig, t0, t1, 13.0, 5.5 + g % 5, 1.5):
        m = 1 if (k * 7 + g) % 3 else -1
        with en(at, lig, t):
            bouche_de_maison(at, 0.30 + 0.1 * (k % 2), m * d, m, 0.13 + 0.04 * (k % 3 == 0))
    for k, t in le_long(lig, t0, t1, 31.0, 20.0 + g % 9, 4.0):
        avaloir(at, lig, t)
    for k, t in le_long(lig, t0, t1, 58.0, 9.0, 3.0):
        with en(at, lig, t):
            plaque(at, rue_de(lig.nom), 0.0, 1.05, d if k % 2 else -d, 1 if k % 2 else -1)


def rue_de(nom):
    return next(a[5] for a in reseau.ARETES if a[0] == nom)


def arc_de_pierre(at, lig, t, large=0.46, epais=0.10, coul=C_TUFFEAU, style=TUFFEAU, nb=14, bas=None):
    """Un doubleau : des claveaux de tuffeau, et une clef un peu plus fière que les autres."""
    with en(at, lig, t):
        arc_libre(at, lig.demi, lig.h1, lig.h2, large, epais, coul, style, nb, bas, round(t))


def arc_libre(at, d, h1, h2, large=0.46, epais=0.10, coul=C_TUFFEAU, style=TUFFEAU, nb=14, bas=None, graine=0):
    """Le même, n'importe où : il enjambe l'axe des x du repère, de z = -d à z = d."""
    bas = h1 if bas is None else bas
    a = np.array(([(-d, bas)] if bas < h1 else []) + arc(d, h1, h2, nb) + ([(d, bas)] if bas < h1 else []))
    n = np.stack([-(a[:, 0]), -(a[:, 1] - h1) * (d / (h2 - h1)) ** 2], 1)
    n[a[:, 1] <= h1 + 1e-6] = np.stack([-np.sign(a[a[:, 1] <= h1 + 1e-6][:, 0]), np.zeros((a[:, 1] <= h1 + 1e-6).sum())], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    dedans = a + n * epais
    lg = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(a, axis=0).T))])
    for k in range(len(a) - 1):
        teinte = mele(coul, fonce(coul, 0.14), alea(k * 3.1 + graine))
        if k in (len(a) // 2 - 1, len(a) // 2) and nb % 2 == 0:
            teinte = clair(coul, 0.15)
        p0, p1, q0, q1 = a[k], a[k + 1], dedans[k], dedans[k + 1]
        pt = lambda x, q: (x, q[1], q[0])
        l2 = large / 2
        for p, nn in (([pt(-l2, q0), pt(l2, q0), pt(l2, q1), pt(-l2, q1)], (0, (n[k] + n[k + 1])[1], (n[k] + n[k + 1])[0])),
                      ([pt(-l2, p0), pt(-l2, q0), pt(-l2, q1), pt(-l2, p1)], (-1, 0, 0)), ([pt(l2, p0), pt(l2, q0), pt(l2, q1), pt(l2, p1)], (1, 0, 0))):
            p = np.array(p, float)
            tri = [[0, 1, 2], [0, 2, 3]]
            if np.cross(p[1] - p[0], p[2] - p[0]) @ np.array(nn, float) < 0:
                tri = [x[::-1] for x in tri]
            normale = np.tile(np.array(nn, float), (4, 1))
            if style == VIEILLE_BRIQUE:                       # des briques posées debout, tout le tour
                uv = [(lg[k], 0), (lg[k], large), (lg[k + 1], large), (lg[k + 1], 0)] if nn[0] == 0 else [(lg[k], 0), (lg[k], epais), (lg[k + 1], epais), (lg[k + 1], 0)]
                at.lot(p, normale, tri, coul, uv, style)
            else:
                at.lot(p, normale, tri, teinte, [(0, lg[k]), (large, lg[k]), (large, lg[k + 1]), (0, lg[k + 1])], UNI)


def bouche_de_maison(s, y, z, m, r):
    """Un bout de tuyau de grès qui sort du mur, et la trace de ce qui en coule."""
    c = -m
    with s.ici((0, y, z)):
        s.nappe(lambda a, b: np.array([(r + 0.035 * b) * math.cos(a * math.tau), (r + 0.035 * b) * math.sin(a * math.tau), c * 0.07]), 14, 1, 0x8A5A44, POTERIE, carte=False, envers=c < 0)
        s.nappe(lambda a, b: np.array([(r + 0.035) * math.cos(a * math.tau), (r + 0.035) * math.sin(a * math.tau), c * 0.07 * b]), 14, 1, 0x7A4C3A, POTERIE, carte=False, envers=c > 0)
        s.poly([(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, math.tau, 15)[:-1]], (0, 0, c * 0.012), (c, 0, 0), (0, 1, 0), 0x15161C, UNI, carte=False)


def avaloir(at, lig, t):
    """Une grille de caniveau, tout en haut de la voûte : le jour de la rue tombe par là."""
    d, h2 = lig.demi, lig.h2
    with en(at, lig, t):
        for z in (-0.36, 0.36):
            at.boite((0, h2 - 0.07, z), (1.10, 0.18, 0.12), C_TUFFEAU, biseau=0.0)
        for x in (-0.55, 0.55):
            at.boite((x, h2 - 0.07, 0), (0.12, 0.18, 0.84), C_TUFFEAU, biseau=0.0)
        at.rect((-0.50, h2 - 0.05, 0.31), (1.00, 0, 0), (0, 0, -0.62), 0xFFFFFF, GRILLE_JOUR, carte=False, uv_taille=(1.0, 0.62), ombre=False)
        at.ciel((0, h2 - 0.18, 0), (0, -1, 0), 0.9, 0.5, 26.0, 0xCFE2FF)
        if not at.fantome:
            b, o = at.repere
            q = b @ np.array([0, h2 - 0.12, 0]) + o
            at.fiche.setdefault("rais", []).append([round(float(k), 2) for k in (*q, 0.42, h2 + 0.1)])


def ovoide(at, lig, t0, t1):
    """Une conduite toute ronde en brique, sans une lampe : la torche du roi y sert vraiment."""
    d, h1, h2 = lig.demi, lig.h1, lig.h2
    balayer(at, lig, t0, t1, [(-d, 0.0), (-d, h1)] + arc(d, h1, h2, 12)[1:-1] + [(d, h1), (d, 0.0)], C_BRIQUE, VIEILLE_BRIQUE)
    balayer(at, lig, t0, t1, [(-0.26, 0.0), (-d, 0.0)], 0x9C8E80, DALLES)
    balayer(at, lig, t0, t1, [(d, 0.0), (0.26, 0.0)], 0x9C8E80, DALLES)
    balayer(at, lig, t0, t1, [(0.26, 0.0), (0.14, -0.05), (0.0, -0.065), (-0.14, -0.05), (-0.26, 0.0)], C_CUNETTE, PIERRE)
    balayer(at, lig, t0, t1, [(0.17, -0.035), (0.0, -0.035), (-0.17, -0.035)], C_EAU, EAU, uv=[1, 0, -1], sens=1.0 if lig.descend else -1.0)
    for k, t in le_long(lig, t0, t1, 6.0, 3.0, 0.6):
        arc_de_pierre(at, lig, t, 0.34, 0.07, 0x8E4F3B, VIEILLE_BRIQUE, 12, 0.0)
    for k, t in le_long(lig, t0, t1, 26.0, 17.0, 3.0):
        avaloir(at, lig, t)
    for k, t in le_long(lig, t0, t1, 60.0, 8.0, 3.0):
        with en(at, lig, t):
            plaque(at, rue_de(lig.nom), 0.0, 1.05, d if k % 2 else -d, 1 if k % 2 else -1)


def tuffeau(at, lig, t0, t1):
    """Les couloirs des églises : la pierre blanche d'Anjou, des lampes à huile, et le silence."""
    d, h1, h2 = lig.demi, lig.h1, lig.h2
    for m in (-1, 1):
        balayer(at, lig, t0, t1, [(m * d, 0.0), (m * d, h1)] if m < 0 else [(m * d, h1), (m * d, 0.0)], C_TUFFEAU, TUFFEAU, uv=[0.0, h1] if m < 0 else [h1, 0.0])
        q = [(m * d, h1 - 0.12), (m * (d - 0.07), h1 - 0.05), (m * (d - 0.07), h1 + 0.03), (m * d, h1 + 0.07)]
        balayer(at, lig, t0, t1, q if m < 0 else q[::-1], clair(C_TUFFEAU, 0.2), UNI, lisse=False)
        q = [(m * d, 0.20), (m * (d - 0.06), 0.16), (m * (d - 0.06), 0.0)]
        balayer(at, lig, t0, t1, (q if m > 0 else q[::-1]), C_TUFFEAU_OMBRE, UNI, lisse=False)
    balayer(at, lig, t0, t1, arc(d, h1, h2, 12), C_TUFFEAU, TUFFEAU, v0=h1)
    balayer(at, lig, t0, t1, [(d, 0.0), (-d, 0.0)], 0xB9AD96, DALLES)
    for k, t in le_long(lig, t0, t1, 5.0, 2.5, 0.7):
        arc_de_pierre(at, lig, t, 0.32, 0.09, clair(C_TUFFEAU, 0.12), TUFFEAU, 12, 0.0)
    for k, t in le_long(lig, t0, t1, 10.0, 5.0, 1.0):
        m = 1 if k % 2 else -1
        with en(at, lig, t):
            console_et_cierge(at, 1.25, m * d, m)


def console_et_cierge(s, y, z, m):
    c = -m
    s.boite((0, y - 0.05, z + c * 0.09), (0.26, 0.05, 0.18), clair(C_TUFFEAU, 0.2), biseau=0.006)
    s.boite((0, y - 0.13, z + c * 0.06), (0.16, 0.12, 0.12), C_TUFFEAU_OMBRE, biseau=0.006)
    s.tour((0, y - 0.025, z + c * 0.10), [(0.030, 0.0), (0.026, 0.10), (0.024, 0.14), (0.0, 0.135)], 0xF6EEDC, 9)
    s.flamme((0, y + 0.145, z + c * 0.10), 0.060)
    s.lampe((0, y + 0.24, z + c * 0.22), 19.0, 0xFFC27A, 0.04, perso=0.8, portee=6.5)


def schiste(at, lig, t0, t1):
    """Les souterrains du château : taillés à même le schiste, étayés de chêne."""
    d, h1, h2 = lig.demi, lig.h1, lig.h2
    prof = [(-d, -0.12), (-d, 0.35), (-d, 0.75), (-d, 1.1), (-d, h1)] + arc(d, h1, h2, 12)[1:-1] + [(d, h1), (d, 1.1), (d, 0.75), (d, 0.35), (d, -0.12)]
    balayer(at, lig, t0, t1, prof, C_SCHISTE, SCHISTE, pas=0.62, bosses=(0.16, 0.95))
    balayer(at, lig, t0, t1, [(d + 0.2, 0.0), (d * 0.5, 0.0), (0, 0), (-d * 0.5, 0.0), (-d - 0.2, 0.0)], 0x7A7470, DALLES, pas=1.2)
    for k, t in le_long(lig, t0, t1, 7.5, 3.4, 0.9):
        with en(at, lig, t):
            etai(at, d - 0.10, h1 + 0.72, k)
    for k, t in le_long(lig, t0, t1, 13.0, 6.2, 1.5):
        m = 1 if k % 2 else -1
        with en(at, lig, t):
            torche_murale(at, 1.55, m * (d - 0.06), m, 32.0)
    for k, t in le_long(lig, t0, t1, 9.0, 1.5, 1.0):
        m = 1 if (k * 5) % 3 else -1
        eboulis(at, lig, t, m, k)


def etai(s, demi, h, k):
    """Deux poteaux, une traverse, deux jambettes : le bois a pris la forme du poids."""
    bois = mele(0x7A5436, 0x5C4030, alea(k * 1.7))
    for m in (-1, 1):
        s.boite((0.02 * m, h / 2, m * (demi - 0.10)), (0.17, h, 0.17), bois, style=BOIS, base=rot((1, 0, 0), 0.03 * m), fil=1)
        s.solide((0, h / 2, m * (demi - 0.10)), (0.18, h, 0.18))
        s.boite((0, h - 0.24, m * (demi - 0.34)), (0.10, 0.62, 0.10), fonce(bois, 0.1), style=BOIS, base=rot((1, 0, 0), m * 0.80), fil=1)
    s.boite((0, h + 0.09, 0), (0.20, 0.20, demi * 2 + 0.16), clair(bois, 0.05), style=BOIS, base=rot((1, 0, 0), 0.015 * (1 if k % 2 else -1)), fil=2)


def eboulis(at, lig, t, m, k):
    with en(at, lig, t):
        for i in range(7):
            a = alea(k * 7.7 + i)
            r = 0.05 + 0.11 * alea(k * 3.3 + i * 1.9)
            at.boite((1.1 * (a - 0.5), r * 0.42, m * (lig.demi - 0.06 - 0.26 * alea(k + i * 5.1))), (r * 1.9, r * 0.8, r * 1.4), mele(C_SCHISTE, 0x8A8078, alea(i + k)), base=rot_y(a * 6) @ rot((1, 0, 0), 0.35 * a), style=SCHISTE, biseau=0.0)


def cuvelage(at, lig, t0, t1):
    """Sous la Maine : des anneaux de fonte boulonnés, un caillebotis, et la rivière qui appuie dessus."""
    d, h1, h2 = lig.demi, lig.h1, lig.h2
    prof = [(-d * 0.92, 0.0), (-d, 0.55), (-d, h1)] + arc(d, h1, h2, 12)[1:-1] + [(d, h1), (d, 0.55), (d * 0.92, 0.0)]
    balayer(at, lig, t0, t1, prof, C_FONTE, FONTE)
    balayer(at, lig, t0, t1, [(d, -0.17), (0.0, -0.17), (-d, -0.17)], 0x2F5F6A, EAU, uv=[1, 0, -1], sens=1.0 if lig.descend else -1.0)
    for m in (-1, 1):
        q = [(m * (d - 0.02), 0.0), (m * (d - 0.55), 0.0)]
        balayer(at, lig, t0, t1, q if m > 0 else q[::-1], 0x6E7278, BETON)
        q = [(m * (d - 0.55), 0.0), (m * (d - 0.55), -0.2)]
        balayer(at, lig, t0, t1, q if m > 0 else q[::-1], 0x5A5E64, BETON)
    # Le caillebotis : des planches en travers, posées sur l'eau.
    for k, t in le_long(lig, t0, t1, 0.42, 0.2, 0.02):
        with en(at, lig, t):
            at.boite((0, -0.012 + 0.004 * alea(k), 0), (0.34, 0.035, (d - 0.53) * 2), mele(0x8A6A4A, 0x6A5442, alea(k * 1.3)), style=BOIS, biseau=0.0, sans="yzZ", fil=2)
    for k, t in le_long(lig, t0, t1, 1.5, 0.75, 0.12):
        anneau_de_fonte(at, lig, t)
    for k, t in le_long(lig, t0, t1, 15.0, 7.5, 2.0):
        m = 1 if k % 2 else -1
        with en(at, lig, t):
            hublot_mural(at, 2.05, m * d * math.sqrt(1 - ((2.05 - h1) / (h2 - h1)) ** 2), m, 0xBFE8C8, 32.0)
    conduite(at, lig, t0, t1, d - 0.22, 1.28, 0.09, 0xC9A23A, 3.0, METAL, 1)


def anneau_de_fonte(at, lig, t, large=0.11, epais=0.12):
    """La bride où deux anneaux se boulonnent."""
    d, h1, h2 = lig.demi, lig.h1, lig.h2
    a = np.array([(-d * 0.92, 0.0), (-d, 0.55), (-d, h1)] + arc(d, h1, h2, 12)[1:-1] + [(d, h1), (d, 0.55), (d * 0.92, 0.0)])
    centre = np.array([0.0, h1 * 0.9])
    n = _unit(centre - a)
    q = a + n * epais
    with en(at, lig, t):
        pt = lambda x, k: np.stack([np.full(len(k), x), k[:, 1], k[:, 0]], 1)
        for x0, k0, x1, k1, nn in ((-large / 2, q, large / 2, q, n), (-large / 2, a, -large / 2, q, None), (large / 2, a, large / 2, q, None)):
            p = np.concatenate([pt(x0, k0), pt(x1, k1)])
            nb = len(a)
            normale = np.concatenate([pt(0, n)] * 2) if nn is not None else np.tile([np.sign(x0), 0, 0], (2 * nb, 1)).astype(float)
            tri = _grille(nb - 1, 1)
            if np.cross(p[tri[6][1]] - p[tri[6][0]], p[tri[6][2]] - p[tri[6][0]]) @ normale[tri[6][0]] < 0:
                tri = tri[:, ::-1]
            at.lot(p, normale, tri, clair(C_FONTE, 0.06), np.concatenate([np.stack([np.zeros(nb), np.arange(nb) * 0.3], 1)] * 2), METAL)
        for k in range(1, len(a) - 1, 2):
            m = (a[k] + q[k]) / 2
            for x in (-large / 2 - 0.012, large / 2 + 0.012):
                at.boite((x, m[1], m[0]), (0.03, 0.045, 0.045), 0x8A9AA0, style=METAL, biseau=0.0)


def mousse(at, lig, t0, t1):
    """La Doutre, sous le niveau de la rivière : tout y pousse."""
    d, h1, h2 = lig.demi, lig.h1, lig.h2
    g = graine_de(lig.nom)
    for m in (-1, 1):
        q = [(m * (d + 0.02), 0.62), (m * (d - 0.05), 0.40), (m * (d - 0.10), 0.14), (m * (d - 0.24), 0.02), (m * (d - 0.36), 0.0)]
        balayer(at, lig, t0, t1, q if m > 0 else q[::-1], C_MOUSSE, VERDURE, pas=0.55, bosses=(0.055, 0.34))
    balayer(at, lig, t0, t1, [(-d, 0.0), (-d, 0.5)] + arc(d, h1, h2, 12) + [(d, 0.5), (d, 0.0)], 0x878D7A, PIERRE, bosses=(0.055, 0.75), pas=1.0)
    sol_a_trottoirs(at, lig, t0, t1, 0x8E9484, 0xA8AC96, 0x586058, 0x3A7A68, -0.13)
    for k, t in le_long(lig, t0, t1, 7.0, 3.5, 0.8):
        arc_de_pierre(at, lig, t, 0.40, 0.09, 0xB4B79E, TUFFEAU, 12, 0.0)
    for k, t in le_long(lig, t0, t1, 3.7, 1.0 + g % 3, 0.6):
        m = 1 if (k * 11 + g) % 5 < 2 else -1
        with en(at, lig, t):
            if (k + g) % 3:
                champignons(at, 0.0, m * (d - 0.20), k, m)
            racines(at, 0.5, h2, d, h1, k)
    for k, t in le_long(lig, t0, t1, 30.0, 14.0 + g % 7, 3.0):
        avaloir(at, lig, t)
    for k, t in le_long(lig, t0, t1, 58.0, 10.0, 3.0):
        with en(at, lig, t):
            plaque(at, rue_de(lig.nom), 0.0, 1.10, d if k % 2 else -d, 1 if k % 2 else -1)


def champignons(s, x, z, k, m, brille=True):
    """Une touffe de champignons qui luisent doucement, comme sur une affiche."""
    for i in range(5):
        a, b = alea(k * 3.7 + i), alea(k * 1.9 + i * 2.3)
        h, r = 0.07 + 0.15 * b, 0.030 + 0.05 * alea(k + i * 7.1)
        px, pz = x + 0.34 * (a - 0.5), z - m * 0.12 * b
        s.tube([(px, 0.0, pz), (px + 0.012 * (a - 0.5), h * 0.6, pz), (px + 0.02 * (a - 0.5), h, pz)], [r * 0.30, r * 0.24, r * 0.20], 0xD9EEDC, 6, LUEUR if brille else UNI, bouts=False)
        s.tour((px + 0.02 * (a - 0.5), h - 0.004, pz), [(0.004, -0.010), (r * 0.7, -0.012), (r, 0.004), (r * 0.86, r * 0.42), (r * 0.42, r * 0.74), (0.0, r * 0.82)], (0x6FE0C8, 0x7CCBEF, 0xA9E58A)[(k + i) % 3], 10, LUEUR if brille else UNI)
    if brille and k % 2:
        s.lampe((x, 0.30, z - m * 0.10), 3.4, 0x7FE8D8, 0.10, perso=0.25, portee=2.6)


def racines(s, x, h2, d, h1, k):
    """Les racines des arbres du boulevard, qui cherchent à boire."""
    z0 = d * 1.3 * (alea(k * 2.1) - 0.5)
    for i in range(7 + k % 4):
        z = z0 + 0.42 * (alea(k * 2.1 + i * 3.3) - 0.5)
        y = h1 + (h2 - h1) * math.sqrt(max(0.0, 1 - (z / d) ** 2))
        l = 0.20 + 0.62 * alea(k * 5.3 + i) ** 1.6
        xx = x + 0.55 * (alea(k + i * 1.7) - 0.5)
        a, b = 0.10 * (alea(i * 2.9 + k) - 0.5), 0.10 * (alea(i * 4.7 + k) - 0.5)
        r = 0.010 + 0.016 * alea(i + k * 1.3)
        s.tube([(xx, y + 0.03, z), (xx + a, y - l * 0.33, z + b), (xx - a * 0.6, y - l * 0.68, z + b * 1.7), (xx + a * 0.9, y - l, z + b * 0.6)], [r, r * 0.8, r * 0.5, r * 0.15], mele(0xA88A62, 0x7E6A4C, alea(i * 1.1 + k)), 5, BOIS, bouts=False)


def vigneron(at, lig, t0, t1):
    """La galerie des vignerons : le tuffeau taillé au pic, des casiers, des tonneaux, une guirlande."""
    d, h1, h2 = lig.demi, lig.h1, lig.h2
    prof = [(-d, -0.10), (-d, 0.5), (-d, 1.0), (-d, h1)] + arc(d, h1, h2, 12)[1:-1] + [(d, h1), (d, 1.0), (d, 0.5), (d, -0.10)]
    balayer(at, lig, t0, t1, prof, C_TUFFEAU, TERRE, pas=0.85, bosses=(0.085, 0.75))
    balayer(at, lig, t0, t1, [(d + 0.12, 0.0), (0, 0), (-d - 0.12, 0.0)], 0xB4A488, TERRE, pas=1.5)
    # La guirlande, au milieu de la voûte, et ses ampoules de toutes les couleurs.
    anneaux_de_cable(at, lig, t0, t1, 0.0, h2 - 0.10, 0x2A2A30, 0.010, 4.0, 0.30)
    for k, t in le_long(lig, t0, t1, 4.0, 2.0, 0.5):
        with en(at, lig, t):
            coul = (0xFFD070, 0xFF9A6A, 0xFFE6A8, 0xE88AA0)[k % 4]
            at.tour((0, h2 - 0.50, 0), [(0.0, -0.075), (0.034, -0.055), (0.040, -0.020), (0.018, 0.020), (0.014, 0.050), (0.0, 0.055)], coul, 9, LUMIERE, vitre=True)
            if k % 2:
                at.lampe((0, h2 - 0.62, 0), 13.0, coul, 0.05, perso=0.6, portee=6.0)
    for k, t in le_long(lig, t0, t1, 11.0, 4.0, 1.2):
        m = 1 if k % 2 else -1
        with en(at, lig, t):
            if k % 3 == 0:
                tonneau_couche(at, 0.0, m * (d - 0.40), 0.36, 0.84, k)
                at.solide((0, 0.36, m * (d - 0.40)), (0.86, 0.72, 0.72))
            else:
                casier(at, 0.0, m * (d - 0.13), m, k)
                at.solide((0, 0.6, m * (d - 0.10)), (1.20, 1.2, 0.30))
    for k, t in le_long(lig, t0, t1, 90.0, 30.0, 4.0):
        with en(at, lig, t):
            plaque(at, rue_de(lig.nom), 0.0, 1.62, d - 0.02 if k % 2 else -d + 0.02, 1 if k % 2 else -1)


def tonneau_couche(s, x, z, r, l, k, y=None, axe_z=False, bois=0x8E5E38):
    """Un tonneau couché le long du mur, cerclé de fer, la bonde sur le dessus."""
    y = r + 0.05 if y is None else y
    b = np.stack([[0, 1, 0], [1, 0, 0], [0, 0, -1]], 1).astype(float)          # son axe suit x
    if axe_z:
        b = rot_y(math.pi / 2) @ b
    prof = [(0.0, -l / 2 + 0.03), (r * 0.80, -l / 2 + 0.03), (r * 0.80, -l / 2), (r * 0.85, -l / 2), (r * 0.94, -l * 0.28), (r, 0.0), (r * 0.94, l * 0.28), (r * 0.85, l / 2), (r * 0.80, l / 2), (r * 0.80, l / 2 - 0.03), (0.0, l / 2 - 0.03)]
    s.tour((x, y, z), prof, mele(bois, 0x6A4630, alea(k)), 16, BOIS, base=b)
    for q in (-0.40, -0.24, 0.24, 0.40):
        rr = r * (1.0 - 0.60 * q * q) + 0.004
        s.tour((x, y, z), [(rr, l * q - 0.020), (rr + 0.006, l * q - 0.018), (rr + 0.006, l * q + 0.018), (rr, l * q + 0.020)], 0x4A4E58, 16, METAL, base=b)
    s.tube([(x, y + r - 0.01, z), (x, y + r + 0.035, z)], 0.026, 0xC9A070, 7, UNI)
    cote = np.array([0, 0, 1.0]) if not axe_z else np.array([1.0, 0, 0])
    for u in (-0.30, 0.30):
        p = np.array([x, 0.05, z]) + (np.array([1.0, 0, 0]) if not axe_z else np.array([0, 0, 1.0])) * l * u
        s.boite(p, (0.10, 0.12, r * 1.3) if not axe_z else (r * 1.3, 0.12, 0.10), 0x6A4C34, style=BOIS, biseau=0.0)
    return cote


def casier(s, x, z, m, k):
    """Un casier à bouteilles : on n'en voit que les culs."""
    c = -m
    for i in range(6):
        for j in range(4):
            if alea(k * 7 + i * 3.1 + j * 1.7) < 0.22:
                continue
            px, py = x - 0.50 + 0.20 * i + 0.05 * (j % 2), 0.16 + 0.22 * j
            coul = (0x3E5A38, 0x4A3A28, 0x2E4A48)[(i + j + k) % 3]
            s.tour((px, py, z), [(0.0, 0.10), (0.018, 0.106), (0.042, 0.12), (0.046, 0.10), (0.046, 0.0)], coul, 9, METAL, base=np.stack([[1, 0, 0], [0, 0, c], [0, 1 if c < 0 else -1, 0]], 1).astype(float))
    for j in range(5):
        s.boite((x, 0.05 + 0.22 * j, z + c * 0.03), (1.24, 0.030, 0.22), 0x7A5638, style=BOIS, biseau=0.0)
    for u in (-0.62, 0.62):
        s.boite((x + u, 0.50, z + c * 0.03), (0.05, 1.0, 0.24), 0x6E4C32, style=BOIS, biseau=0.0, fil=1)


def technique(at, lig, t0, t1):
    """La galerie technique : du béton, des tuyaux de toutes les couleurs, et des néons."""
    d, h1, h2 = lig.demi, lig.h1, lig.h2
    for m in (-1, 1):
        mur = lambda a, b: [(m * d, a), (m * d, b)] if m < 0 else [(m * d, b), (m * d, a)]
        balayer(at, lig, t0, t1, mur(0.0, 0.22), 0x4E545C, UNI)
        balayer(at, lig, t0, t1, mur(0.22, 1.02), 0x5E9AA0 if m < 0 else 0x5E9AA0, BETON, v0=0.22)
        balayer(at, lig, t0, t1, mur(1.02, 1.10), 0xF2E6C0, UNI)
        balayer(at, lig, t0, t1, mur(1.10, h1), 0xC2C6C4, BETON, v0=1.10)
        balayer(at, lig, t0, t1, [(m * d, h1), (m * (d - 0.4), h2)] if m < 0 else [(m * (d - 0.4), h2), (m * d, h1)], 0xB4B9BA, BETON)
    balayer(at, lig, t0, t1, [(-d + 0.4, h2), (d - 0.4, h2)], 0xB0B5B8, BETON)
    balayer(at, lig, t0, t1, [(d, 0.0), (-d, 0.0)], 0x8E949A, BETON)
    balayer(at, lig, t0, t1, [(-0.47, 0.004), (-0.55, 0.004)], 0xE8B93C, UNI, carte=True)
    balayer(at, lig, t0, t1, [(0.55, 0.004), (0.47, 0.004)], 0xE8B93C, UNI, carte=True)
    for z, y, r, coul, pas in ((-d + 0.17, 2.28, 0.10, 0x3F86B4, 5.0), (-d + 0.15, 2.02, 0.07, 0xD2574A, 4.0), (-d + 0.12, 1.84, 0.045, 0xE8B93C, 3.0), (-d + 0.11, 1.72, 0.035, 0x5FA05A, 3.0)):
        conduite(at, lig, t0, t1, z, y, r, coul, pas, METAL, -1)
    # Le chemin de câbles, à droite.
    a, b = entre_murs(lig, t0, t1, d - 0.33)
    for y in (2.30, 2.02):
        balayer(at, lig, a, b, [(d - 0.03, y), (d - 0.33, y)], 0x8C939A, UNI, carte=False, envers=True)
        balayer(at, lig, a, b, [(d - 0.33, y + 0.055), (d - 0.33, y)], 0x9AA2A8, UNI, carte=False, envers=True)
        for i, coul in enumerate((0x2A2C34, 0xD0703A, 0x3E6EA8, 0x2A2C34)):
            anneaux_de_cable(at, lig, t0, t1, d - 0.09 - 0.065 * i, y + 0.035, coul, 0.020, 2.4, 0.0)
    for k, t in le_long(lig, t0, t1, 2.4, 1.2, 0.3):
        with en(at, lig, t):
            for y in (2.27, 1.99):
                at.boite((0, y, d - 0.17), (0.04, 0.03, 0.34), 0x767D84, style=METAL, biseau=0.0)
    for k, t in le_long(lig, t0, t1, 11.0, 5.0, 1.5):
        with en(at, lig, t):
            neon(at, 0.0, h2, 1.2, 0xE4F2FF if k % 5 != 3 else 0xFFE2C4, 52.0)
    for k, t in le_long(lig, t0, t1, 10.4, 7.0, 1.0):
        with en(at, lig, t):
            at.boite((0, 1.25, h2 * 0) if False else (0, h2 / 2, -d + 0.03), (0.22, h2, 0.06), 0x9AA0A2, style=BETON, biseau=0.0)
            at.boite((0, h2 / 2, d - 0.03), (0.22, h2, 0.06), 0x9AA0A2, style=BETON, biseau=0.0)
    for k, t in le_long(lig, t0, t1, 27.0, 13.0, 3.0):
        m = 1 if k % 2 else -1
        with en(at, lig, t):
            armoire(at, 0.0, m * d, m, k)
    for k, t in le_long(lig, t0, t1, 62.0, 9.0, 3.0):
        with en(at, lig, t):
            plaque(at, rue_de(lig.nom), 0.0, 1.45, d if k % 2 else -d, 1 if k % 2 else -1)


def neon(s, x, h, l, coul, force):
    s.boite((x, h - 0.05, 0), (l + 0.10, 0.07, 0.16), 0xD8DCDE, biseau=0.0)
    s.tube([(x - l / 2, h - 0.115, 0), (x + l / 2, h - 0.115, 0)], 0.022, mele(coul, 0xFFFFFF, 0.6), 8, LUMIERE)
    s.lots[-1]["vitre"] = s.lots[-2]["vitre"] = s.lots[-3]["vitre"] = True
    s.ciel((x, h - 0.16, 0), (0, -1, 0), l, 0.10, force, coul, LAMPES)
    if not s.fantome:
        b, o = s.repere
        p = b @ np.array([x, h - 0.3, 0.0]) + o
        s.fiche.setdefault("lampes", []).append([round(float(k), 2) for k in p] + [0.9, 7.5, "%06x" % coul, LAMPES])


def armoire(s, x, z, m, k):
    """Une armoire électrique. Elle ronronne. On ne sait pas ce qu'elle alimente."""
    c = -m
    coul = (0x7E8C8A, 0xA8684A, 0x6E86A0)[k % 3]
    s.boite((x, 0.92, z + c * 0.12), (0.72, 1.30, 0.24), coul, biseau=0.008)
    s.solide((x, 0.92, z + c * 0.12), (0.72, 1.30, 0.24))
    s.boite((x, 0.92, z + c * 0.243), (0.62, 1.18, 0.012), clair(coul, 0.10), biseau=0.004)
    for i in range(3):
        s.boule((x - 0.16 + 0.16 * i, 1.36, z + c * 0.253), (0.022, 0.022, 0.012), (0xE85A4A, 0x7FE07A, 0xF2C24C)[i], 8, 4, LUMIERE)
    for i in range(6):
        s.boite((x, 0.50 + 0.035 * i, z + c * 0.252), (0.36, 0.012, 0.008), fonce(coul, 0.35), biseau=0.0)
    pts = [(-0.07, -0.05), (0.07, -0.05), (0.0, 0.075)]
    u = (c, 0, 0)
    s.poly(pts, (x, 1.10, z + c * 0.252), u, (0, 1, 0), 0xF2C24C, UNI, carte=False)


def romaine(at, lig, t0, t1):
    """Sous la première ville, Juliomagus : petits moellons, lits de briques, enduit rouge au pied du mur."""
    d, h1, h2 = lig.demi, lig.h1, lig.h2
    for m in (-1, 1):
        balayer(at, lig, t0, t1, [(m * d, 0.0), (m * d, h1)] if m < 0 else [(m * d, h1), (m * d, 0.0)], 0xC2B294, OPUS, uv=[0.0, h1] if m < 0 else [h1, 0.0])
        q = [(m * d, h1 - 0.05), (m * (d - 0.08), h1 - 0.02), (m * (d - 0.08), h1 + 0.05), (m * d, h1 + 0.05)]
        balayer(at, lig, t0, t1, q if m < 0 else q[::-1], 0xB9664A, UNI, lisse=False)
    balayer(at, lig, t0, t1, arc(d - 0.0, h1, h2, 12), 0xBDB09A, OPUS, v0=h1)
    balayer(at, lig, t0, t1, [(d, 0.0), (-d, 0.0)], 0xC08F78, DALLES)
    for k, t in le_long(lig, t0, t1, 6.0, 3.0, 0.9):
        arc_de_pierre(at, lig, t, 0.44, 0.09, 0xB86A4C, VIEILLE_BRIQUE, 14, 0.0)
    for k, t in le_long(lig, t0, t1, 9.0, 5.8, 1.0):
        m = 1 if k % 2 else -1
        with en(at, lig, t):
            lampe_a_huile(at, 0.0, 1.30, m * d, m)


def lampe_a_huile(s, x, y, z, m, console=True):
    c = -m
    if console:
        s.boite((x, y - 0.04, z + c * 0.10), (0.24, 0.05, 0.20), 0xB9664A, biseau=0.005)
    s.tour((x, y - 0.015, z + c * 0.10), [(0.0, 0.0), (0.045, 0.0), (0.066, 0.022), (0.060, 0.042), (0.022, 0.050), (0.016, 0.044), (0.0, 0.044)], 0xC77A50, 14, POTERIE)
    s.tube([(x, y + 0.012, z + c * 0.15), (x, y + 0.022, z + c * 0.205)], [0.026, 0.016], 0xC77A50, 7, POTERIE)
    s.flamme((x, y + 0.050, z + c * 0.205), 0.050)
    s.lampe((x, y + 0.15, z + c * 0.25), 17.0, 0xFFBE74, 0.04, perso=0.8, portee=6.5)


GALERIES = {"collecteur": collecteur, "ovoide": ovoide, "tuffeau": tuffeau, "schiste": schiste, "cuvelage": cuvelage, "mousse": mousse, "vigneron": vigneron, "technique": technique, "romaine": romaine}


def galerie(at, lig, t0, t1):
    if t1 - t0 < 0.05:
        return
    if not at.fantome:
        solide_de_galerie(at, lig, t0, t1)
    GALERIES[lig.sorte](at, lig, t0, t1)


# --- Les regards : une chambre ronde là où les galeries se croisent, et l'échelle qui remonte vers la rue ------------------------------------

MUR, BASSIN, CHEMINEE = 3.62, 1.32, 0.86            # hauteur du mur, rayon du bassin sous la grille, rayon du puits


def portes_de(nom):
    """Les galeries qui partent de ce regard : [angle, sorte, tracé, bout], triées."""
    x, z, _, r, _ = reseau.NOEUDS[nom]
    res = []
    for a in reseau.ARETES:
        for bout, ou in ((0, a[1]), (1, a[2])):
            if ou == nom:
                l = LIGNES[a[0]]
                q = l.ou(r + 1.0 if bout == 0 else l.long - r - 1.0)[0]
                res.append([math.atan2(q[2] - z, q[0] - x), a[3], l, bout])
    return sorted(res, key=lambda k: k[0])


def couronne(at, r, profil, coul, style, a0=0.0, a1=math.tau, nb=40, dur=False, v0=0.0, lisse=True):
    """Un profil [(retrait vers le centre, hauteur), …] de bas en haut, tourné tout autour ; il regarde vers le centre."""
    prof = np.asarray(profil, float)
    if not lisse:
        for p, q in zip(prof[:-1], prof[1:]):
            couronne(at, r, [p, q], coul, style, a0, a1, nb, dur, v0)
        return
    long = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])

    def f(s, t):
        a = a0 + (a1 - a0) * s
        u = t * long[-1]
        e, y = np.interp(u, long, prof[:, 0]), np.interp(u, long, prof[:, 1])
        return np.array([(r - e) * math.cos(a), y, (r - e) * math.sin(a)])
    at.nappe(f, max(2, int(round(nb * (a1 - a0) / math.tau))), max(1, len(prof) - 1 if len(prof) < 4 else 2 * (len(prof) - 1)), coul, style, taille=(abs(a1 - a0) * r, float(long[-1])),
             uv=lambda s, t: ((a0 + (a1 - a0) * s) * r, v0 + t * long[-1]))
    at.lots[-1]["dur"] = dur


def grille(at, x, z, demi_x, demi_z, rond=0.0, pas=0.115):
    """Un caillebotis de fonte au ras du sol, sur l'eau : des barres selon z, trois traverses. `rond` : découpé en rond."""
    nb = int(demi_x * 2 / pas)
    for k in range(nb + 1):
        xx = -demi_x + 2 * demi_x * k / max(nb, 1)
        l = demi_z if not rond else math.sqrt(max(0.0, rond ** 2 - xx ** 2))
        if l > 0.05:
            at.boite((x + xx, -0.022, z), (0.030, 0.044, 2 * l), 0x515A62, style=METAL, biseau=0.0, sans="yzZ")
    for u in (-0.6, 0.0, 0.6):
        l = demi_x if not rond else math.sqrt(max(0.0, rond ** 2 - (demi_z * u) ** 2))
        at.boite((x, -0.030, z + demi_z * u), (2 * l, 0.030, 0.045), 0x48515A, style=METAL, biseau=0.0, sans="yxX")


STYLES_REGARD = {
    # sol, pied du mur, mur, voûte : (couleur, matière)
    "brique": ((C_DALLE, DALLES), (C_SCHISTE, SCHISTE), (C_BRIQUE, VIEILLE_BRIQUE), (C_BRIQUE, VIEILLE_BRIQUE), C_TUFFEAU),
    "mousse": ((0x8E9484, DALLES), (0x6E7A6C, SCHISTE), (0x8A9078, PIERRE), (0x8C907C, PIERRE), 0xB4B79E),
    "beton": ((0x8E949A, BETON), (0x5E9AA0, BETON), (0xA4ACAE, BETON), (0x9CA4A8, BETON), 0xBCC4C4),
}
REGARDS = {
    "roi": "brique", "toussaint": "brique", "freppel": "brique", "oisellerie": "brique", "ralliement": "brique", "baudriere": "brique", "poissonnerie": "brique",
    "port": "brique", "carmes": "mousse", "beaurepaire": "mousse", "laiterie": "mousse", "academie": "beton", "marceau": "beton", "gare": "brique",
}


def regard(at, nom):
    """La chambre d'un regard, au centre de son repère : y = 0 est le trottoir des galeries."""
    x0, z0, y0, R, _ = reseau.NOEUDS[nom]
    genre = REGARDS[nom]
    sol, pied, mur, voute, pierre = STYLES_REGARD[genre]
    portes = portes_de(nom)
    H = MUR + (0.5 if R > 4.2 else 0.0)
    haut_dome = H + 0.42 * R
    cheminee = haut_dome + 1.7
    demi = [math.asin(l.demi / R) for _, _, l, _ in portes]
    nb = len(portes)
    pans = []
    for i in range(nb):
        a0 = portes[i][0] + demi[i]
        a1 = portes[(i + 1) % nb][0] - demi[(i + 1) % nb]
        while a1 < a0:
            a1 += math.tau
        pans.append((a0, a1))
    if nb == 1:
        pans = [(portes[0][0] + demi[0], portes[0][0] - demi[0] + math.tau)]
    # Le mur, entre les galeries, puis au-dessus d'elles.
    for a0, a1 in pans:
        couronne(at, R, [(0.0, 0.0), (0.0, 0.62)], pied[0], pied[1], a0, a1, 44)
        couronne(at, R, [(0.0, 0.62), (0.0, H)], mur[0], mur[1], a0, a1, 44, v0=0.62)
        for y, e, h in ((0.62, 0.05, 0.14),):
            couronne(at, R, [(0.0, y - h / 2 - e), (e, y - h / 2), (e, y + h / 2), (0.0, y + h / 2 + e)], pierre, UNI, a0, a1, 44, lisse=False)
    for (a, sorte, l, _), dm in zip(portes, demi):
        def seuil(s):
            u = math.sin(a0 + (a1 - a0) * s - a) * R
            if sorte == "technique":
                return l.h1 + (l.h2 - l.h1) * min(1.0, (l.demi - abs(u)) / 0.4)
            return l.h1 + (l.h2 - l.h1) * math.sqrt(max(0.0, 1.0 - (u / l.demi) ** 2))
        a0, a1 = a - dm, a + dm
        at.nappe(lambda s, t: np.array([R * math.cos(a0 + (a1 - a0) * s), seuil(s) + (H - seuil(s)) * t, R * math.sin(a0 + (a1 - a0) * s)]), 16, 2, mur[0], mur[1],
                 taille=(2 * dm * R, H - l.h1), uv=lambda s, t: ((a0 + (a1 - a0) * s) * R, seuil(s) + (H - seuil(s)) * t))
        encadrer(at, a, l, R, pierre, sorte)
        nom_de_rue = rue_de(l.nom)
        lp = R - 0.10 - (0.30 + 0.062 * len(nom_de_rue)) ** 2 / (8 * R)
        with at.ici((lp * math.cos(a), 0, lp * math.sin(a)), base=np.stack([[-math.sin(a), 0, math.cos(a)], [0, 1, 0], [-math.cos(a), 0, -math.sin(a)]], 1)):
            plaque_a_plat(at, nom_de_rue, min(l.h2 + 0.52, H - 0.20))
    # La corniche, la coupole, la cheminée et son ciel.
    couronne(at, R, [(0.0, H - 0.22), (0.10, H - 0.10), (0.10, H + 0.02), (0.0, H + 0.02)], pierre, UNI, nb=44, lisse=False)
    prof = [(R - CHEMINEE) * (1 - math.cos(k * math.pi / 16)) for k in range(9)]
    couronne(at, R, [(p, H + (haut_dome - H) * math.sin(k * math.pi / 16)) for k, p in enumerate(prof)], voute[0], voute[1], nb=44, v0=H)
    couronne(at, CHEMINEE, [(0.0, haut_dome - 0.02), (0.0, cheminee)], pied[0], pied[1], nb=20)
    couronne(at, CHEMINEE, [(0.0, haut_dome - 0.10), (-0.16, haut_dome - 0.06), (-0.16, haut_dome + 0.10)], pierre, UNI, nb=20, lisse=False)
    for k in range(8):                                 # les nervures de la coupole
        a = portes[0][0] + demi[0] + 0.35 + math.tau * k / 8
        pts = [np.array([(R - p + 0.02) * math.cos(a), H + (haut_dome - H) * math.sin(j * math.pi / 16), (R - p + 0.02) * math.sin(a)]) for j, p in enumerate(prof)]
        at.tube(pts, 0.085, pierre, 6, UNI, bouts=False)
    at.poly([(CHEMINEE * math.cos(k * math.tau / 20), CHEMINEE * math.sin(k * math.tau / 20)) for k in range(20)], (0, cheminee, 0), (1, 0, 0), (0, 0, 1), 0xFFFFFF, GRILLE_JOUR, carte=False, ombre=False)
    at.ciel((0, cheminee - 0.12, 0), (0, -1, 0), 1.35, 1.35, 95.0, 0xD4E4FF)
    if not at.fantome:
        b, o = at.repere
        q = b @ np.array([0, cheminee - 0.1, 0]) + o
        at.fiche.setdefault("rais", []).append([round(float(k), 2) for k in (*q, 0.80, cheminee)])
        at.fiche["sortie"] = [round(float(k), 3) for k in o]
        at.fiche["rayon"] = R
    # Le sol : des secteurs dallés, le bassin sous sa grille, et les rigoles.
    rigoles = [(p[0], p[2]) for p in portes if p[2].cunette > 0]
    _sol_du_regard(at, R, rigoles, sol)
    echelle_de_regard(at, _mur_libre(pans), cheminee)
    libres = sorted(pans, key=lambda p: p[0] - p[1]) if nom not in DECORS else []
    for k, (a0, a1) in enumerate(libres[:2]):
        if (a1 - a0) * R < 0.9:
            continue
        a = (a0 + a1) / 2 + (0.0 if (a1 - a0) * R < 3.0 else 0.30 * (a1 - a0) * (1 if k else -1))
        with at.ici((R * math.cos(a), 0, R * math.sin(a)), base=np.stack([[-math.sin(a), 0, math.cos(a)], [0, 1, 0], [-math.cos(a), 0, -math.sin(a)]], 1)):
            hublot_mural(at, 2.45, 0.0, -1, 0xE8F2FF if genre == "beton" else (0xD8F0B8 if genre == "mousse" else CHAUD), 17.0)
    if nom in DECORS:
        DECORS[nom](at, R, pans, portes)
    if nom in AJOUTS:                                  # contre le plus long mur, un peu à côté du milieu
        a0, a1 = libres[0]
        a = (a0 + a1) / 2 + 0.17 * (a1 - a0)
        with at.ici((R * math.cos(a), 0, R * math.sin(a)), base=np.stack([[-math.sin(a), 0, math.cos(a)], [0, 1, 0], [-math.cos(a), 0, -math.sin(a)]], 1)):
            AJOUTS[nom](at)
    if not at.fantome:
        _dur_du_regard(at, R, portes, demi, pans, H)


def plaque_a_plat(s, texte, y, taille=1.0):
    l = (0.30 + 0.062 * len(texte)) * taille
    s.boite((0, y, 0.0), (l, 0.30 * taille, 0.05), 0x2E8B68, biseau=0.004, sans="z")
    s.boite((0, y, 0.020), (l - 0.05, 0.25 * taille, 0.02), 0x2A4F9A, biseau=0.003, sans="z")
    s.ecriteau(texte.upper(), (0, y, 0.034), 0.0, int(46 * taille), 0xFFFFFF)


def encadrer(at, a, l, R, pierre, sorte):
    """Les claveaux autour de la bouche d'une galerie, sur le mur rond."""
    f, r = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
    if sorte == "technique":
        pts = [(-l.demi, 0.0), (-l.demi, l.h1), (-l.demi + 0.4, l.h2), (l.demi - 0.4, l.h2), (l.demi, l.h1), (l.demi, 0.0)]
        fin = []
        for p, q in zip(pts[:-1], pts[1:]):
            m = max(1, int(np.hypot(q[0] - p[0], q[1] - p[1]) / 0.42))
            fin += [(p[0] + (q[0] - p[0]) * k / m, p[1] + (q[1] - p[1]) * k / m) for k in range(m)]
        pts = np.array(fin + [pts[-1]])
    else:
        n = 4
        pts = np.array([(-l.demi, l.h1 * k / n) for k in range(n)] + arc(l.demi, l.h1, l.h2, 14) + [(l.demi, l.h1 * (n - 1 - k) / n) for k in range(n)])
    tg = _unit(np.gradient(pts, axis=0))
    dehors = np.stack([-tg[:, 1], tg[:, 0]], 1)
    sur = lambda q, rho: f * math.sqrt(max(rho ** 2 - q[0] ** 2, 0.01)) + r * q[0] + np.array([0, q[1], 0])
    for k in range(len(pts) - 1):
        jambe = pts[k][1] < l.h1 - 0.01 or pts[k + 1][1] < l.h1 - 0.01
        large = (0.40 if k % 2 else 0.27) if jambe and sorte != "technique" else (0.30 if sorte != "technique" else 0.16)
        if not jambe and k == len(pts) // 2 - 1 and sorte != "technique":
            large = 0.42
        d0, d1 = (dehors[k], dehors[k + 1]) if not jambe else ((dehors[k] + dehors[k + 1]) / 2,) * 2
        a0, a1, b0, b1 = pts[k], pts[k + 1], pts[k] + d0 * large, pts[k + 1] + d1 * large
        teinte = mele(pierre, fonce(pierre, 0.16), alea(k * 2.7 + a))
        rho = R - 0.055
        q = [sur(a0, rho), sur(a1, rho), sur(b1, rho), sur(b0, rho)]
        for p, vers in ((q, -f), ([sur(a0, R + 0.02), sur(a1, R + 0.02), sur(a1, rho), sur(a0, rho)], -(r * dehors[k][0] + np.array([0, dehors[k][1], 0]))), ([sur(b0, R), sur(b1, R), sur(b1, rho), sur(b0, rho)], r * dehors[k][0] + np.array([0, dehors[k][1], 0]))):
            p = np.array(p)
            t = [[0, 1, 2], [0, 2, 3]]
            if np.cross(p[1] - p[0], p[2] - p[0]) @ vers < 0:
                t = [z[::-1] for z in t]
            at.lot(p, np.tile(vers, (4, 1)), t, teinte, [(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)], UNI)


def _arc(r, a0, a1, pas=0.16):
    while a1 < a0:
        a1 += math.tau
    n = max(2, int((a1 - a0) / pas))
    return [(r * math.cos(a0 + (a1 - a0) * k / n), r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


def _sol_du_regard(at, R, rigoles, sol):
    haut = lambda pts, y, coul, style: (at.poly([(z, x) for x, z in pts], (0, y, 0), (0, 0, 1), (1, 0, 0), coul, style))
    if not rigoles:
        haut(_arc(R + 0.02, 0.0, math.tau)[:-1], 0.0, sol[0], sol[1])
        at.poly([(z * 1.0, x * 1.0) for x, z in _arc(0.95, 0, math.tau)[:-1]], (0, 0.004, 0), (0, 0, 1), (1, 0, 0), fonce(sol[0], 0.12), sol[1], carte=True)
        return
    n = len(rigoles)
    eau_y, fond = -0.20, -0.55
    for i in range(n):
        a, l = rigoles[i]
        b, m = rigoles[(i + 1) % n]
        if n == 1:
            b = a + math.tau
        ca, cb = l.cunette, m.cunette
        exterieur = _arc(R + 0.02, a + math.asin(ca / R), b - math.asin(cb / R))
        interieur = _arc(BASSIN, a + math.asin(ca / BASSIN), b - math.asin(cb / BASSIN), 0.24)
        haut(exterieur + interieur[::-1], 0.0, sol[0], sol[1])
        # Le bord du bassin.
        a0, a1 = a + math.asin(ca / BASSIN), b - math.asin(cb / BASSIN)
        while a1 < a0:
            a1 += math.tau
        couronne(at, BASSIN, [(0.0, fond), (0.0, 0.0)], C_CUNETTE, PIERRE, a0, a1, 32)
    haut(_arc(BASSIN, 0, math.tau)[:-1], eau_y, C_EAU, EAU)
    at.lots[-1]["uv"] = at.lots[-1]["uv"] * [1.0, 1.0 / BASSIN]
    grille(at, 0, 0, BASSIN - 0.02, BASSIN - 0.02, BASSIN - 0.01)
    at.tour((0, 0, 0), [(BASSIN + 0.10, 0.0), (BASSIN + 0.08, 0.016), (BASSIN, 0.016), (BASSIN - 0.02, 0.0)][::-1], 0x5A636B, 32, METAL)
    for a, l in rigoles:
        f = np.array([math.cos(a), math.sin(a)])
        with at.ici((0, 0, 0), base=np.stack([[f[0], 0, f[1]], [0, 1, 0], [-f[1], 0, f[0]]], 1)):
            de, fin = math.sqrt(BASSIN ** 2 - l.cunette ** 2), math.sqrt(R ** 2 - l.cunette ** 2) + 0.05
            c = l.cunette
            for m in (-1, 1):
                o, u = ((de, fond, m * c), (fin - de, 0, 0)) if m < 0 else ((fin, fond, m * c), (de - fin, 0, 0))
                at.rect(o, u, (0, -fond, 0), C_CUNETTE, PIERRE)
            at.rect((de, eau_y, c), (fin - de, 0, 0), (0, 0, -2 * c), C_EAU, EAU)
            q = at.lots[-1]["uv"]
            at.lots[-1]["uv"] = np.stack([q[:, 0], q[:, 1] / c - 1.0], 1)
            grille(at, (de + fin) / 2, 0, (fin - de) / 2, c + 0.03)


def _mur_libre(pans):
    a0, a1 = max(pans, key=lambda p: p[1] - p[0])
    return (a0 + a1) / 2


def echelle_de_regard(at, a, haut):
    """L'échelle de fer, droite dans le rai de lumière."""
    with at.ici((0, 0, 0), base=np.stack([[-math.sin(a), 0, math.cos(a)], [0, 1, 0], [-math.cos(a), 0, -math.sin(a)]], 1)):
        z = -CHEMINEE + 0.14
        for x in (-0.23, 0.23):
            at.boite((x, haut / 2 - 0.05, z), (0.045, haut - 0.1, 0.020), 0x7A4A3A, style=ROUILLE, biseau=0.0, fil=1)
        for k in range(int((haut - 0.3) / 0.29)):
            at.tube([(-0.23, 0.30 + 0.29 * k, z), (0.23, 0.30 + 0.29 * k, z)], 0.014, 0x8A5A44, 5, ROUILLE, bouts=False)
        at.solide((0, 1.2, z), (0.56, 2.4, 0.10))
        if not at.fantome:
            b, o = at.repere
            at.fiche["echelle"] = [round(float(k), 3) for k in b @ np.array([0, 0, z]) + o]


def _dur_du_regard(at, R, portes, demi, pans, H):
    def tri(*p):
        b, o = at.repere
        at.sol.append(np.array(p, float).reshape(-1, 3) @ b.T + o)
    c = [np.array([R * 1.02 * math.cos(k * math.tau / 24), 0, R * 1.02 * math.sin(k * math.tau / 24)]) for k in range(25)]
    y = lambda p, h: p + np.array([0, h, 0])
    for p, q in zip(c[:-1], c[1:]):
        tri([0, 0, 0], p, q)
        tri([0, H + 0.42 * R + 0.3, 0], y(p, H), y(q, H))
    for a0, a1 in pans:
        n = max(1, int(math.ceil((a1 - a0) / 0.24)))
        s = [np.array([R * math.cos(a0 + (a1 - a0) * k / n), 0, R * math.sin(a0 + (a1 - a0) * k / n)]) for k in range(n + 1)]
        for p, q in zip(s[:-1], s[1:]):
            tri(y(p, -0.2), y(q, -0.2), y(q, H + 0.1))
            tri(y(p, -0.2), y(q, H + 0.1), y(p, H + 0.1))
    for (a, _, l, _), dm in zip(portes, demi):
        p, q = (np.array([R * math.cos(k), 0, R * math.sin(k)]) for k in (a - dm, a + dm))
        tri(y(p, l.h2 - 0.02), y(q, l.h2 - 0.02), y(q, H + 0.1))
        tri(y(p, l.h2 - 0.02), y(q, H + 0.1), y(p, H + 0.1))


DECORS = {}
AJOUTS = {}
LIGNES = {}


def charger_lignes():
    if not LIGNES:
        traces = reseau.tout()
        for a in reseau.ARETES:
            LIGNES[a[0]] = Ligne(a[0], *traces[a[0]], a)
    return LIGNES


# --- Les morceaux ----------------------------------------------------------------------------------------------------------------------------

def troncons(lig):
    a, b = 0.0, lig.long
    nb = max(1, int(round((b - a) / TRONCON)))
    return [(a + (b - a) * k / nb, a + (b - a) * (k + 1) / nb) for k in range(nb)]


def unites():
    """Tout ce qu'il faut cuire : {nom : (sorte, …)}."""
    import souterrains  # noqa: F401  (ses décors s'ajoutent aux regards)
    import ardoisieres  # noqa: F401  (et la mine, aux galeries et aux salles)
    charger_lignes()
    res = {}
    for nom, lig in LIGNES.items():
        for k, (t0, t1) in enumerate(troncons(lig)):
            res["%s_%d" % (nom, k)] = ("galerie", nom, t0, t1)
    for nom in reseau.NOEUDS:
        res["r_" + nom] = ("regard", nom)
    for nom in reseau.SALLES:
        res["s_" + nom] = ("salle", nom)
    res["t_ligne"] = ("tuile", "ligne")
    return res


def poser_regard(at, nom):
    x, z, y, _, _ = reseau.NOEUDS[nom]
    with at.ici((x, y, z)):
        regard(at, nom)


def poser_salle(at, nom):
    import souterrains
    import ardoisieres  # noqa: F401
    (x, z, y), axe, _ = reseau.SALLES[nom]
    d = np.array(axe) / np.hypot(*axe)
    with at.ici((x, y, z), base=np.stack([[d[0], 0, d[1]], [0, 1, 0], [-d[1], 0, d[0]]], 1)):
        if nom in souterrains.SALLES:
            souterrains.SALLES[nom](at)


def bouts_voisins(at, nom, sauf=()):
    """Les premiers mètres des galeries qui arrivent ici, en fantôme : elles éclairent, et font de l'ombre."""
    for a in reseau.ARETES:
        lig = LIGNES[a[0]]
        for bout, ou in ((0, a[1]), (1, a[2])):
            if ou.split(".")[0] == nom and a[0] not in sauf:
                r = lig.r0 if bout == 0 else lig.r1
                m = min(MARGE + r, lig.long)
                galerie(at, lig, *((0.0, m) if bout == 0 else (lig.long - m, lig.long)))


def monter(at, u):
    """Bâtit un morceau et ses voisins ; l'origine du morceau devient le zéro de son maillage."""
    sorte, nom = u[0], u[1]
    if sorte == "tuile":                                    # hors du réseau : le décor de la draisine
        import ardoisieres
        o = np.zeros(3)
        ardoisieres.tuile(at)
    elif sorte == "galerie":
        lig = LIGNES[nom]
        t0, t1 = u[2], u[3]
        o = lig.ou((t0 + t1) / 2)[0]
        at.repere = (np.eye(3), -o)
        galerie(at, lig, t0, t1)
        at.fantome = True
        if t0 > 0.0:
            galerie(at, lig, max(0.0, t0 - MARGE), t0)
        if t1 < lig.long:
            galerie(at, lig, t1, min(lig.long, t1 + MARGE))
        a = next(k for k in reseau.ARETES if k[0] == nom)
        for ou, touche in ((a[1], t0 < MARGE), (a[2], t1 > lig.long - MARGE)):
            if touche:
                (poser_salle if "." in ou else poser_regard)(at, ou.split(".")[0])
    else:
        table = reseau.NOEUDS if sorte == "regard" else {k: v[0] for k, v in reseau.SALLES.items()}
        x, z, y = table[nom][:3]
        o = np.array([x, y, z])
        at.repere = (np.eye(3), -o)
        (poser_regard if sorte == "regard" else poser_salle)(at, nom)
        at.fantome = True
        bouts_voisins(at, nom)
    at.fantome = False
    if sorte == "salle":
        axe = np.array(reseau.SALLES[nom][1]) / np.hypot(*reseau.SALLES[nom][1])
        at.fiche["axe"] = [round(float(k), 5) for k in axe]
    at.fiche["origine"] = [round(float(k), 4) for k in o]
    at.fiche["sorte"] = sorte
    at.fiche["nom"] = nom


def ecrire_sol(at, dossier):
    """Ce que l'on heurte, en triangles : <nom>.sol."""
    morceaux = [t for t in at.sol]
    for l in at.lots:
        if l.get("dur") and not l["fantome"]:
            morceaux.append(l["p"][l["t"]].reshape(-1, 3))
    for x, y, z, l, h, p, a in at.solides:                   # les boîtes et les colonnes aussi
        b = rot_y(a)
        c = np.array([[i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)], float) * [l / 2, h / 2, p / 2] @ b.T + [x, y, z]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        morceaux.append(np.array([c[[q[0], q[1], q[2], q[0], q[2], q[3]]] for q in f]).reshape(-1, 3))
    for x, y, z, r, h in at.colonnes:
        c = [np.array([x + r * math.cos(k * math.tau / 10), y, z + r * math.sin(k * math.tau / 10)]) for k in range(11)]
        haut = np.array([0, h, 0])
        for p, q in zip(c[:-1], c[1:]):
            morceaux.append(np.array([p, q, q + haut, p, q + haut, p + haut, [x, y + h, z], p + haut, q + haut]))
    at.sol, at.solides, at.colonnes = [], [], []
    tout = np.concatenate(morceaux) if morceaux else np.zeros((0, 3))
    t = tout.reshape(-1, 3, 3)
    t = t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-6]
    os.makedirs(dossier, exist_ok=True)
    t.astype("<f4").tofile(os.path.join(dossier, at.nom + ".sol"))
    return len(t)
