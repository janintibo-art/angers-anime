"""Les toits des grandes églises : une nef, un transept, une abside, au lieu d'un seul toit plus large que les murs."""
import math

import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from shapely import STRtree

PAS = 1.0


def _rectangle(dedans, libre):
    """Le rectangle entièrement posé sur les murs qui couvre le plus de place encore nue : (gain, i0, i1, j0, j1)."""
    n, m = dedans.shape
    plein = np.pad(np.cumsum(np.cumsum(dedans, 0), 1), ((1, 0), (1, 0)))
    nu = np.pad(np.cumsum(np.cumsum(libre, 0), 1), ((1, 0), (1, 0)))
    mieux = (0.0,)
    for i0 in range(n):
        for i1 in range(i0 + 5, n + 1):
            a, b = plein[i1] - plein[i0], nu[i1] - nu[i0]
            aire = (a[None, :] - a[:, None])            # [j0, j1]
            j = np.arange(m + 1)
            voulu = (i1 - i0) * (j[None, :] - j[:, None])
            ok = (aire >= 0.985 * voulu) & (j[None, :] - j[:, None] >= 5)
            gain = np.where(ok, (b[None, :] - b[:, None]) - 0.12 * aire, 0)
            k = int(gain.argmax())
            if gain.flat[k] > mieux[0]:
                mieux = (float(gain.flat[k]), i0, i1, k // (m + 1), k % (m + 1))
    return mieux


def en_croix(d):
    """Remplace dans `d` chaque toit qui déborde de son bâtiment. Rend le nombre de toits refaits."""
    murs = [p for p in d["prismes"] if p[0] == "b" and p[3] > 3]
    formes = [Polygon(np.array(p[4][0]).reshape(-1, 2), [np.array(t).reshape(-1, 2) for t in p[4][1:]]).buffer(0) for p in murs]
    if not formes:
        return 0
    arbre = STRtree(formes)
    neufs, refaits = [], 0
    for t in d.get("toits", []):
        c = np.array(t[3], float).reshape(-1, 2)
        q = Polygon(c).buffer(0)
        dessous = shapely.union_all([formes[i] for i in arbre.query(q, predicate="intersects") if murs[i][3] >= t[1] - 0.7]).intersection(q)
        if q.difference(dessous).area < max(100.0, 0.18 * q.area) or dessous.is_empty:
            neufs.append(t)
            continue
        refaits += 1
        a, b = (c[0], c[1]) if math.dist(c[0], c[1]) >= math.dist(c[1], c[2]) else (c[1], c[2])
        u = (b - a) / np.linalg.norm(b - a)
        n = np.array([-u[1], u[0]])
        o = c.mean(0)
        s, v = (c - o) @ u, (c - o) @ n
        x, y = np.arange(s.min(), s.max(), PAS) + PAS / 2, np.arange(v.min(), v.max(), PAS) + PAS / 2
        X, Y = np.meshgrid(x, y, indexing="ij")
        large = dessous.buffer(0.7)                     # contreforts et décrochements ne comptent pas
        dedans = shapely.contains_xy(large, o[0] + X * u[0] + Y * n[0], o[1] + X * u[1] + Y * n[1])
        libre, nef = dedans.copy(), None
        for _ in range(7):
            r = _rectangle(dedans, libre)
            if r[0] < 38:
                break
            _, i0, i1, j0, j1 = r
            libre[i0:i1, j0:j1] = False
            s0, s1, v0, v1 = x[i0] - PAS / 2, x[i1 - 1] + PAS / 2, y[j0] - PAS / 2, y[j1 - 1] + PAS / 2
            coins = [o + u * p + n * w for p, w in ((s0, v0), (s1, v0), (s1, v1), (s0, v1))]
            travers = min(s1 - s0, v1 - v0)
            haut = min(max(0.44 * travers, 2.6), 11.0)
            if nef is None:
                nef = (s0, s1, v0, v1, haut)
            else:
                haut = min(haut, nef[4] - 0.3)          # le faîte de la nef domine
            neufs.append([t[0], t[1], round(haut, 2), [round(float(w), 2) for p in coins for w in p]])
        # Le chevet arrondi : un cône au bout de la nef.
        s0, s1, v0, v1, haut = nef
        rayon = (v1 - v0) / 2
        for bout, sens in ((s1, 1), (s0, -1)):
            au_dela = (X * sens > bout * sens) & (np.abs(Y - (v0 + v1) / 2) < rayon) & libre
            if au_dela.sum() > 0.5 * rayon * rayon:
                p = o + u * (bout - sens * rayon * 0.35) + n * (v0 + v1) / 2
                portee = (X[au_dela] * sens).max() - (bout - sens * rayon * 0.35) * sens
                d.setdefault("fleches", []).append([t[0], round(float(p[0]), 2), round(float(p[1]), 2), t[1], round(float(min(portee, rayon)) + 0.3, 2), round(t[1] + haut - 0.2, 2), 16])
    d["toits"] = neufs
    return refaits
