"""Pose les sols sur le terrain : chaque rue, trottoir, pelouse est découpé par les triangles du relief.

Une forme plate devient une nappe de triangles dont tous les coins sont posés exactement sur le sol, plus
quelques centimètres : l'ordre des couches (pavé, pelouse, chaussée, trottoir, rails) reste celui d'avant.
"""
import math
import os
import sys

import mapbox_earcut
import numpy as np
import shapely
from scipy.ndimage import gaussian_filter
from shapely.geometry import Polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rtin  # noqa: E402

GRAIN = 1 / 64.0             # les coins tombent sur une grille de 1,6 cm : rien ne bâille entre deux morceaux


def ouvrir(chemin):
    d = np.load(chemin)
    return Terrain(d["h"].astype(np.float64), d["tri"].astype(int), float(d["x0"]), float(d["z0"]), float(d["pas"]), d["eaux"])


class Terrain:
    """Une grille d'altitudes et les triangles qui la couvrent (rtin.py)."""

    def __init__(self, h, tri, x0, z0, pas, eaux=()):
        self.h, self.tri, self.x0, self.z0, self.pas, self.eaux = h, tri, x0, z0, pas, eaux
        c = np.empty((len(self.tri), 4, 2))
        for k in range(3):
            c[:, k, 0] = self.x0 + self.tri[:, 2 * k] * self.pas
            c[:, k, 1] = self.z0 + self.tri[:, 2 * k + 1] * self.pas
        c[:, 3] = c[:, 0]
        self.coins = c
        self.formes = shapely.polygons(c)
        self.arbre = shapely.STRtree(self.formes)
        # Pente de chaque triangle, et normales douces aux sommets de la grille.
        y = self.h[self.tri[:, 1::2], self.tri[:, 0::2]]
        u, v = c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]
        du, dv = y[:, 1] - y[:, 0], y[:, 2] - y[:, 0]
        det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
        self.gx = (du * v[:, 1] - dv * u[:, 1]) / det
        self.gz = (dv * u[:, 0] - du * v[:, 0]) / det
        self.pente = np.hypot(self.gx, self.gz)
        self.nz, self.nx = np.gradient(self.h, self.pas)
        # Raideur ressentie à pied : la pente moyenne sur quelques mètres.
        flou = 2.5 / self.pas
        self.raideur = np.hypot(gaussian_filter(self.nx, flou), gaussian_filter(self.nz, flou))

    def y(self, x, z):
        return rtin.lire(self.h, self.x0, self.z0, self.pas, x, z)

    def entre(self, x, z, *champs):
        """La valeur de chaque champ (une grille comme celle du sol) en ces points."""
        u = np.clip((np.asarray(x) - self.x0) / self.pas, 0, self.h.shape[1] - 1.000001)
        v = np.clip((np.asarray(z) - self.z0) / self.pas, 0, self.h.shape[0] - 1.000001)
        i, j = u.astype(int), v.astype(int)
        u, v = u - i, v - j
        return [(a[j, i] * (1 - u) + a[j, i + 1] * u) * (1 - v) + (a[j + 1, i] * (1 - u) + a[j + 1, i + 1] * u) * v for a in champs]

    def normale(self, x, z):
        s = self.entre(x, z, self.nx, self.nz)
        n = np.column_stack([-s[0], np.ones(len(s[0])), -s[1]])
        return n / np.linalg.norm(n, axis=1, keepdims=True)


def trianguler(formes):
    """Triangles d'une liste de polygones : (coins (n, 3, 2), numéro du polygone de chacun)."""
    formes = np.asarray(formes, dtype=object)
    if not len(formes):
        return np.empty((0, 3, 2)), np.empty(0, int)
    sortie, qui = [], []
    trous = shapely.get_num_interior_rings(formes)
    n = shapely.get_num_coordinates(formes)
    plein = trous == 0
    # Les formes sans trou, rangées par nombre de coins : en éventail quand elles sont convexes.
    reste = [np.flatnonzero(~plein)]
    for k in np.unique(n[plein]):
        idx = np.flatnonzero(plein & (n == k))
        p = shapely.get_coordinates(formes[idx]).reshape(len(idx), k, 2)[:, :-1]
        m = k - 1
        if m < 3:
            continue
        a, b, c = p, np.roll(p, -1, 1), np.roll(p, -2, 1)
        tour = (b[..., 0] - a[..., 0]) * (c[..., 1] - b[..., 1]) - (b[..., 1] - a[..., 1]) * (c[..., 0] - b[..., 0])
        convexe = (tour >= -1e-9).all(1) | (tour <= 1e-9).all(1)
        q = p[convexe]
        for j in range(1, m - 1):
            sortie.append(np.stack([q[:, 0], q[:, j], q[:, j + 1]], 1))
            qui.append(idx[convexe])
        reste.append(idx[~convexe])
    for i in np.concatenate(reste):
        g = formes[i]
        anneaux = [np.asarray(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
        pts = np.concatenate(anneaux)
        t = mapbox_earcut.triangulate_float64(pts, np.cumsum([len(r) for r in anneaux]).astype(np.uint32)).reshape(-1, 3)
        if len(t):
            sortie.append(pts[t])
            qui.append(np.full(len(t), i))
    t, qui = np.concatenate(sortie), np.concatenate(qui)
    aire = np.abs((t[:, 1, 0] - t[:, 0, 0]) * (t[:, 2, 1] - t[:, 0, 1]) - (t[:, 1, 1] - t[:, 0, 1]) * (t[:, 2, 0] - t[:, 0, 0])) / 2
    return t[aire > 2e-4], qui[aire > 2e-4]


def decouper(terrain, formes, hauteurs=None):
    """Coupe chaque forme par les triangles du terrain : (coins (n, 3, 2), numéro de forme, numéro de triangle).

    Avec les hauteurs des couches, un triangle que les couches du dessus recouvrent en entier n'est pas gardé."""
    formes = np.asarray(formes, dtype=object)
    shapely.prepare(formes)
    fi, ti = terrain.arbre.query(formes, predicate="intersects")
    if hauteurs is not None:
        hauteurs = np.asarray(hauteurs)
        garde = np.ones(len(fi), bool)
        for h in np.unique(hauteurs)[:-1]:
            dessus = shapely.union_all(formes[hauteurs > h]).buffer(-0.01)
            shapely.prepare(dessus)
            i = np.flatnonzero(hauteurs[fi] == h)
            u, no = np.unique(ti[i], return_inverse=True)
            garde[i] = ~shapely.covers(dessus, terrain.formes[u])[no.reshape(-1)]
        fi, ti = fi[garde], ti[garde]
    dedans = shapely.covers(formes[fi], terrain.formes[ti])
    t = [terrain.coins[ti[dedans]][:, :3]]
    f, k = [fi[dedans]], [ti[dedans]]
    fi, ti = fi[~dedans], ti[~dedans]
    p = shapely.intersection(formes[fi], terrain.formes[ti], grid_size=GRAIN)
    p, no = shapely.get_parts(p, return_index=True)
    ok = (shapely.get_type_id(p) == 3) & (shapely.area(p) > 0.003)
    p, no = p[ok], no[ok]
    c, qui = trianguler(p)
    t.append(c)
    f.append(fi[no[qui]])
    k.append(ti[no[qui]])
    return np.concatenate(t), np.concatenate(f), np.concatenate(k)
