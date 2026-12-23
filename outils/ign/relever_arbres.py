"""Relève chaque arbre dans le LiDAR HD de l'IGN : sa place, sa hauteur, la largeur de son houppier.

Utilisation : python3 outils/ign/relever_arbres.py dossier_ign sortie.npz dossier_brut [dossier_brut…]
Les dossiers bruts sont ceux de telecharger_overture.py : leurs bâtiments et leurs ponts sont masqués, comme ceux de l'IGN.
Un arbre est un sommet du relevé (4 points au mètre carré), hors des toits, des ponts et des lignes électriques, que la photo
aérienne montre vert. Sortie : x, z, h (m), r (m), sombre (0 à 1 : un conifère est sombre et étroit), puis les buissons,
de 1 à 3 m de haut : bx, bz, bh, br.
"""
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
import shapely
from rasterio import features
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely import wkt as swkt
from shapely.geometry import box
from shapely.ops import substring
from shapely.strtree import STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import construire_ville as cv  # noqa: E402
from releve import PAS, X0, X1, Z0, Z1, Releve  # noqa: E402

TUILE, MARGE = 400.0, 12.0
MINI = 3.0                       # en dessous, c'est un buisson
BUISSON = 0.9                    # en dessous, c'est de l'herbe


def lignes(g):
    return [l for l in getattr(g, "geoms", [g]) if l.geom_type == "LineString"]


def masques(dossier, bruts, releve):
    """Tout ce qui est haut sans être un arbre."""
    formes = [f["g"].buffer(0.7) for f in releve.fiches]
    for brut in bruts:
        for o in cv.lire(brut, "buildings"):
            if "OpenStreetMap" in ((o.get("sources") or [{}])[0].get("dataset") or ""):
                formes.append(cv.vers_local(swkt.loads(o["wkt"])).buffer(0.7))
        for o in cv.lire(brut, "segments"):
            for d in (o.get("road_flags") or []) + (o.get("rail_flags") or []):
                if "is_bridge" in d.get("values", []):
                    a, b = d.get("between") or [0.0, 1.0]
                    for l in lignes(cv.vers_local(swkt.loads(o["wkt"]))):
                        formes.append(substring(l, a * l.length, b * l.length).buffer(cv.LARGEURS.get(o.get("class"), 4) / 2 + 2.0))
    for nom, large in (("construction_surfacique", 1.5), ("construction_lineaire", 1.5), ("ligne_electrique", 7.0), ("pylone", 7.0), ("construction_ponctuelle", 4.0),
                       ("reservoir", 2.0)):
        with open(os.path.join(dossier, nom + ".json"), encoding="utf-8") as f:
            for o in json.load(f):
                formes.append(cv.vers_local(shapely.force_2d(shapely.from_wkt(o["wkt"]))).buffer(large))
    return [g for g in formes if not g.is_empty]


def sommets(h, mini, maxi, ecart):
    """Les sommets d'une nappe de hauteurs, du plus haut au plus bas, à bonne distance les uns des autres : (j, i, hauteur)."""
    haut = (h >= mini) & (h < maxi) & (h >= ndimage.maximum_filter(h, size=5) - 1e-4)
    j, i = np.nonzero(haut)
    v = h[j, i]
    ordre = np.argsort(-v)
    j, i, v = j[ordre], i[ordre], v[ordre]
    if len(v) == 0:
        return []
    pts = np.column_stack([i, j]) * PAS
    arbre = cKDTree(pts)
    libre = np.ones(len(v), bool)
    res = []
    for k in range(len(v)):
        if libre[k]:
            res.append((int(j[k]), int(i[k]), float(v[k])))
            for q in arbre.query_ball_point(pts[k], ecart(v[k])):
                if q > k:
                    libre[q] = False
    return res


def travailler(coin):
    x0, z0 = coin
    ax, az, bx, bz = max(x0 - MARGE, X0), max(z0 - MARGE, Z0), min(x0 + TUILE + MARGE, X1), min(z0 + TUILE + MARGE, Z1)
    i0, i1, j0, j1 = int(round((ax - X0) / PAS)), int(round((bx - X0) / PAS)), int(round((az - Z0) / PAS)), int(round((bz - Z0) / PAS))
    h = np.asarray(R.mnh[j0:j1, i0:i1], np.float32) / 100.0
    zone = box(ax, az, bx, bz)
    durs = [FORMES[k] for k in INDEX.query(zone, predicate="intersects")]
    if durs:
        h[features.rasterize([(g, 1) for g in durs], out_shape=h.shape, transform=(PAS, 0, ax, 0, PAS, az), fill=0, dtype=np.uint8) == 1] = 0.0
    # Un fil, un mât, un lampadaire : trop minces pour être un houppier.
    h = ndimage.grey_opening(np.clip(h, 0.0, 45.0), size=(3, 3))
    c = np.asarray(R.photo[j0:j1, i0:i1], np.float32)
    clair = c.mean(-1)
    vert = 2.0 * c[..., 1] - c[..., 0] - c[..., 2]

    def houppier(jj, ii, hh, portee):
        """Ce qui entoure un sommet à plus de la moitié de sa hauteur : rayon, verdeur, clarté."""
        n = int(portee / PAS)
        a, b, d, e = max(jj - n, 0), jj + n + 1, max(ii - n, 0), ii + n + 1
        yy, xx = np.ogrid[a - jj:min(b, h.shape[0]) - jj, d - ii:min(e, h.shape[1]) - ii]
        feuillage = (yy * yy + xx * xx <= n * n) & (h[a:b, d:e] > 0.55 * hh)
        return math.sqrt(feuillage.sum() * PAS * PAS / math.pi), float(vert[a:b, d:e][feuillage].mean()), float(clair[a:b, d:e][feuillage].mean())

    arbres, buissons = [], []
    for jj, ii, hh in sommets(ndimage.gaussian_filter(h, 0.9), MINI, 99.0, lambda v: 1.0 + 0.16 * v):
        x, z = ax + (ii + 0.5) * PAS, az + (jj + 0.5) * PAS
        if not (x0 <= x < x0 + TUILE and z0 <= z < z0 + TUILE):
            continue
        r, g, l = houppier(jj, ii, hh, 2.0 + 0.22 * hh)
        # Ni vert ni à l'ombre : une grue, un camion, une tribune.
        if r >= 0.9 and (l <= 1.0 or g > 2.0 or (g > -4.0 and l < 72.0)):
            arbres.append((x, z, hh, r, max(0.0, min(1.0, (78.0 - l) / 40.0)) if l > 1.0 else 0.5))
    # Les buissons et les haies basses, loin du bord des houppiers ; bien verts, sinon ce sont des voitures.
    bas = np.where(ndimage.maximum_filter(h, size=5) < MINI, h, 0.0)
    for jj, ii, hh in sommets(ndimage.gaussian_filter(bas, 0.7), BUISSON, MINI, lambda v: 1.9):
        x, z = ax + (ii + 0.5) * PAS, az + (jj + 0.5) * PAS
        if not (x0 <= x < x0 + TUILE and z0 <= z < z0 + TUILE):
            continue
        r, g, l = houppier(jj, ii, hh, 1.8)
        if r >= 0.7 and g > 5.0 and l > 1.0:
            buissons.append((x, z, float(h[jj, ii]), r))
    return np.array(arbres, np.float32).reshape(-1, 5), np.array(buissons, np.float32).reshape(-1, 4)


def main():
    global R, FORMES, INDEX
    dossier, sortie, bruts = sys.argv[1], sys.argv[2], sys.argv[3:]
    R = Releve(dossier)
    FORMES = masques(dossier, bruts, R)
    INDEX = STRtree(FORMES)
    coins = [(x, z) for x in np.arange(X0, X1, TUILE) for z in np.arange(Z0, Z1, TUILE)]
    with Pool(4) as p:
        lots = p.map(travailler, coins, chunksize=4)
    t, b = (np.concatenate([l[k] for l in lots]) for k in (0, 1))
    np.savez_compressed(sortie, x=t[:, 0], z=t[:, 1], h=t[:, 2], r=t[:, 3], sombre=t[:, 4], bx=b[:, 0], bz=b[:, 1], bh=b[:, 2], br=b[:, 3])
    print(len(t), "arbres ; hauteurs", np.percentile(t[:, 2], [5, 25, 50, 75, 95]).round(1), "; houppiers", np.percentile(t[:, 3], [5, 50, 95]).round(1),
          ";", len(b), "buissons")


if __name__ == "__main__":
    main()
