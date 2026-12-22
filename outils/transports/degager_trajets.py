"""Retire de la ville le mobilier et les arbres qui se trouvent sur le passage du bus et des taxis.

Utilisation : python3 outils/transports/degager_trajets.py trajets.json donnees/angers_centre.json
Le fichier trajets.json vient de exporter_trajets.gd. Les murs ne bougent pas : ils sont seulement
signalés. Relancer ensuite fabriquer_reseau.py, placer_stations.py, puis outils/plan/fabriquer_plan.gd.
"""
import json
import math
import sys

from shapely.geometry import Point, Polygon
from shapely.strtree import STRtree

from fabriquer_reseau import A_PART, GABARITS, RAYONS

MARGE = 0.2


def balayer(points, ferme, longueur, largeur, empattement):
    """Les rectangles occupés par le véhicule tout le long du trajet (posé sur ses deux essieux)."""
    nb = len(points)
    for i in range(nb):
        a, b = points[i], points[(i + empattement) % nb if ferme else min(i + empattement, nb - 1)]
        d = math.dist(a, b)
        if d < 0.5:
            continue
        ux, uz = (b[0] - a[0]) / d, (b[1] - a[1]) / d
        cx, cz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        yield Polygon([(cx + ux * p - uz * q, cz + uz * p + ux * q) for p, q in
                       ((longueur / 2, largeur / 2), (-longueur / 2, largeur / 2), (-longueur / 2, -largeur / 2), (longueur / 2, -largeur / 2))])


def forme(sorte, o):
    if sorte in RAYONS:
        return Point(o[0], o[1]).buffer(RAYONS[sorte])
    l, e = GABARITS[sorte]
    c, s = math.cos(o[2]), math.sin(o[2])
    return Polygon([(o[0] + c * a - s * b, o[1] + s * a + c * b) for a, b in ((l / 2, e / 2), (-l / 2, e / 2), (-l / 2, -e / 2), (l / 2, -e / 2))])


def main():
    with open(sys.argv[1]) as f:
        trajets = json.load(f)
    with open(sys.argv[2]) as f:
        ville = json.load(f)
    gabarits = list(balayer(trajets["bus"], True, 11.0 + MARGE, 2.55 + 2 * MARGE, 6))
    vus = set()
    for _, _, points in trajets["courses"]:
        for k, g in enumerate(balayer(points, False, 4.4 + MARGE, 1.9 + 2 * MARGE, 3)):
            cle = (round(points[k][0]), round(points[k][1]), round(points[min(k + 3, len(points) - 1)][0]), round(points[min(k + 3, len(points) - 1)][1]))
            if cle not in vus:                          # beaucoup de trajets empruntent les mêmes rues
                vus.add(cle)
                gabarits.append(g)
    index = STRtree(gabarits)
    retires = {}
    for sorte in ville["objets"]:
        if sorte in A_PART:
            continue
        gardes = [o for o in ville["objets"][sorte] if len(index.query(forme(sorte, o), predicate="intersects")) == 0]
        if len(gardes) != len(ville["objets"][sorte]):
            retires[sorte] = len(ville["objets"][sorte]) - len(gardes)
            ville["objets"][sorte] = gardes
    gardes = [a for a in ville["arbres"] if len(index.query(Point(a[0], a[1]).buffer(0.35 * a[2]), predicate="intersects")) == 0]
    if len(gardes) != len(ville["arbres"]):
        retires["arbre"] = len(ville["arbres"]) - len(gardes)
        ville["arbres"] = gardes
    print("retirés :", retires or "rien")
    for p in ville["prismes"]:
        if p[0] == "b" and p[2] < 2.8 and p[3] > 0.3:
            mur = Polygon(list(zip(p[4][0][0::2], p[4][0][1::2]))).buffer(0)
            pire = max((gabarits[i].intersection(mur).area for i in index.query(mur, predicate="intersects")), default=0)
            if pire > 0.05:
                print("  mur accroché vers", [round(c) for c in mur.centroid.coords[0]], "sur %.2f m²" % pire)
    with open(sys.argv[2], "w") as f:
        json.dump(ville, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
