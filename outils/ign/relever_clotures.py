"""Relève ce qui borde les jardins : le long de chaque limite du cadastre, une haie, un mur, ou rien.

Utilisation : python3 outils/ign/relever_clotures.py dossier_ign sortie.npz
Le relevé laser donne la hauteur, la photo aérienne la couleur. Sortie, un tableau « murs » par morceau de limite :
  x0, z0, x1, z1   ses deux bouts ;
  sorte            0 rien qui se voie du ciel, 1 une haie, 2 un mur ;
  h                sa hauteur (m) ;
  cote             0 entre deux jardins, 1 ou -1 : la rue est à gauche ou à droite (l'espace public n'est pas cadastré).
"""
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
import shapely
from shapely.geometry import LineString, Point, box
from shapely.ops import linemerge, unary_union
from shapely.strtree import STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import construire_ville as cv  # noqa: E402
from releve import PAS, X0, X1, Z0, Z1, Releve  # noqa: E402

TUILE = 400.0
PAS_LIGNE = 4.0
TRAVERS = (-1.0, -0.5, 0.0, 0.5, 1.0)


def parcelles(dossier):
    with open(os.path.join(dossier, "parcelles.json"), encoding="utf-8") as f:
        for o in json.load(f):
            yield from cv.polygones(cv.vers_local(shapely.from_wkt(o["wkt"])).buffer(0))


def ranger(v, combien):
    return np.clip(v, 0, combien - 1)


def lire(x, z):
    j, i = ranger(((z - Z0) / PAS).astype(int), R.mnh.shape[0]), ranger(((x - X0) / PAS).astype(int), R.mnh.shape[1])
    c = R.photo[j, i].astype(np.float32)
    return R.mnh[j, i] / 100.0, 2.0 * c[..., 1] - c[..., 0] - c[..., 2], c.mean(-1)


def travailler(coin):
    zone = box(coin[0], coin[1], coin[0] + TUILE, coin[1] + TUILE)
    autour = [PARCELLES[k] for k in INDEX.query(zone, predicate="intersects")]
    if not autour:
        return []
    index = STRtree(autour)
    maisons = unary_union([f["g"].buffer(0.5) for f in (R.fiches[k] for k in R.index.query(zone, predicate="intersects"))])
    lignes = unary_union([p.boundary for p in autour]).intersection(zone).difference(maisons)
    lignes = [l for l in getattr(lignes, "geoms", [lignes]) if l.geom_type == "LineString"]
    if lignes:
        u = linemerge(lignes) if len(lignes) > 1 else lignes[0]
        lignes = [l.simplify(0.15) for l in getattr(u, "geoms", [u])]
    res = []
    for ligne in lignes:
        pts = list(ligne.coords)
        for (ax, az), (bx, bz) in zip(pts, pts[1:]):
            long = math.dist((ax, az), (bx, bz))
            if long < 1.2:
                continue
            ux, uz = (bx - ax) / long, (bz - az) / long
            n = max(1, round(long / PAS_LIGNE))
            morceaux = []
            for k in range(n):
                s = np.arange(k * long / n + 0.25, (k + 1) * long / n, PAS)
                x = np.stack([ax + ux * s - uz * e for e in TRAVERS])
                z = np.stack([az + uz * s + ux * e for e in TRAVERS])
                h, vert, clair = lire(x, z)
                haut = float(np.median(h.max(0)))
                franc = float((h.max(0) > 0.55).mean())              # une haie ou un mur se suivent ; un buisson, non
                verte = float(np.median(vert[1:4]))
                if haut < 0.55 or franc < 0.6:
                    sorte = 0
                elif haut > 3.4:
                    # Sous un arbre, la limite ne se voit pas : on la devine à ce que montre le bas du relevé.
                    sorte = 0
                else:
                    sorte = 1 if verte > 4.0 or (verte > -1.0 and float(np.median(clair[1:4])) < 70) else 2
                morceaux.append([sorte, haut])
            # Un trou d'un seul morceau entre deux semblables est un défaut du relevé.
            for k in range(1, n - 1):
                if morceaux[k][0] == 0 and morceaux[k - 1][0] == morceaux[k + 1][0] != 0:
                    morceaux[k] = [morceaux[k - 1][0], (morceaux[k - 1][1] + morceaux[k + 1][1]) / 2]
            m = Point(ax + ux * long / 2, az + uz * long / 2)
            gauche, droite = (len(index.query(Point(m.x + uz * e, m.y - ux * e), predicate="within")) > 0 for e in (0.6, -0.6))
            cote = 0 if gauche == droite else (-1 if gauche else 1)
            debut = 0
            for k in range(1, n + 1):
                if k < n and morceaux[k][0] == morceaux[debut][0] and abs(morceaux[k][1] - morceaux[debut][1]) < 0.7:
                    continue
                h = float(np.median([q[1] for q in morceaux[debut:k]]))
                a, b = debut * long / n, k * long / n
                res.append((ax + ux * a, az + uz * a, ax + ux * b, az + uz * b, morceaux[debut][0], h, cote))
                debut = k
    return res


def main():
    global R, PARCELLES, INDEX
    dossier, sortie = sys.argv[1:3]
    R = Releve(dossier)
    PARCELLES = [p for p in parcelles(dossier) if p.area < 6000]     # les grands champs n'ont pas de clôture
    INDEX = STRtree(PARCELLES)
    coins = [(x, z) for x in np.arange(X0, X1, TUILE) for z in np.arange(Z0, Z1, TUILE)]
    with Pool(4) as p:
        t = np.array([m for lot in p.imap(travailler, coins, chunksize=4) for m in lot], np.float32)
    np.savez_compressed(sortie, murs=t)
    long = np.hypot(t[:, 2] - t[:, 0], t[:, 3] - t[:, 1])
    print(len(t), "morceaux ;", {n: "%.0f km" % (long[t[:, 4] == k].sum() / 1000) for k, n in enumerate(("rien", "haies", "murs"))},
          "; au bord des rues %.0f km" % (long[t[:, 6] != 0].sum() / 1000))


if __name__ == "__main__":
    main()
