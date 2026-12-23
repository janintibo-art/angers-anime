"""Écarte les murs qui se superposent exactement : deux volumes voisins qui partagent la même façade scintilleraient.

Utilisation :  python3 ecarter_murs.py centre_a_plat.json sud_a_plat.bin centre_sortie.json sud_sortie.bin
Le mur du volume le plus bas recule de quatre centimètres : celui du plus haut le cache.
Se place juste avant outils/commerces/poser_commerces.py, qui pose les boutiques sur les murs définitifs.
"""
import json
import math
import os
import sys

import numpy as np
import shapely
from shapely.strtree import STRtree

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(ICI, "..", "transports"), os.path.join(ICI, "..")]
import equiper_sud as es  # noqa: E402

RECUL = 0.04


def lire(lieu, prismes):
    for no, p in enumerate(prismes):
        if p[0] != "b":
            continue
        for a, anneau in enumerate(p[4]):
            n = len(anneau) // 2
            for i in range(n):
                j = (i + 1) % n
                if math.dist(anneau[2 * i:2 * i + 2], anneau[2 * j:2 * j + 2]) > 0.5:
                    yield (lieu, no, a, i, j), anneau[2 * i:2 * i + 2] + anneau[2 * j:2 * j + 2] + [p[2], p[3]]


def superposes(m):
    """Les paires de murs du même plan, tournés du même côté, qui ont une surface en commun."""
    lignes = shapely.linestrings(m[:, :4].reshape(-1, 2, 2))
    a, b = STRtree(lignes).query(lignes, predicate="dwithin", distance=0.035)
    garde = a < b
    a, b = a[garde], b[garde]
    d = m[:, 2:4] - m[:, :2]
    long = np.hypot(d[:, 0], d[:, 1])
    d /= long[:, None]
    meme_sens = (d[a] * d[b]).sum(1) > 0.995
    t0, t1 = ((m[b, :2] - m[a, :2]) * d[a]).sum(1), ((m[b, 2:4] - m[a, :2]) * d[a]).sum(1)
    e0 = (m[b, 0] - m[a, 0]) * d[a, 1] - (m[b, 1] - m[a, 1]) * d[a, 0]
    e1 = (m[b, 2] - m[a, 0]) * d[a, 1] - (m[b, 3] - m[a, 1]) * d[a, 0]
    debut, fin = np.maximum(np.minimum(t0, t1), 0), np.minimum(np.maximum(t0, t1), long[a])
    ecart = np.abs(e0 + (e1 - e0) * np.clip(((debut + fin) / 2 - t0) / np.where(np.abs(t1 - t0) < 1e-6, 1, t1 - t0), 0, 1))
    commun = np.minimum(m[a, 5], m[b, 5]) - np.maximum(m[a, 4], m[b, 4])
    bon = meme_sens & (fin - debut > 0.4) & (commun > 0.3) & (ecart < 0.03)
    return a[bon], b[bon], ((fin - debut) * commun)[bon]


def main():
    centre, sud, centre_sortie, sud_sortie = sys.argv[1:5]
    ville, paquet = json.load(open(centre, encoding="utf-8")), es.Paquet(sud)
    lieux = {"centre": ville["prismes"]}
    for cle in paquet.table["carres"]:
        lieux[cle] = paquet.carre(*(int(v) for v in cle.split("_")))["prismes"]
    for tour in range(9):
        cles, murs = zip(*(e for lieu, prismes in lieux.items() for e in lire(lieu, prismes)))
        a, b, surface = superposes(np.array(murs))
        print("tour", tour, ":", len(a), "paires,", round(float(surface.sum())), "m²", flush=True)
        if not len(a):
            break
        reculs = {}
        for i, j in zip(a, b):
            # Le plus bas recule ; à hauteur égale, le second.
            perdant = i if murs[i][5] < murs[j][5] else j
            reculs[cles[perdant]] = True
        touches = {}
        for lieu, no, r, i, j in reculs:
            q = lieux[lieu][no][4][r]
            dx, dz = q[2 * j] - q[2 * i], q[2 * j + 1] - q[2 * i + 1]
            l = math.hypot(dx, dz)
            for k in (i, j):
                touches.setdefault((lieu, no, r, k), []).append((-dz / l * RECUL, dx / l * RECUL))
        for (lieu, no, r, k), vers in touches.items():
            q = lieux[lieu][no][4][r]
            # Deux murs alignés qui reculent ensemble ne reculent leur coin commun qu'une fois.
            x = max((v[0] for v in vers), key=abs)
            z = max((v[1] for v in vers), key=abs)
            q[2 * k], q[2 * k + 1] = round(q[2 * k] + x, 2), round(q[2 * k + 1] + z, 2)
            if lieu != "centre":
                paquet.change(*(int(v) for v in lieu.split("_")))
    paquet.ecrire(sud_sortie)
    with open(centre_sortie, "w", encoding="utf-8") as f:
        json.dump(ville, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
