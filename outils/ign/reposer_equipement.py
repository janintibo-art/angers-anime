"""Rééquipe un sud refait : poteaux du bus, distributeurs, stations de taxis et panneaux reviennent exactement à leur place.

Utilisation : python3 outils/ign/reposer_equipement.py ancien_sud.bin sud_neuf.bin centre_neuf.json reseau.json trajets.json sud_sortie.bin centre_sortie.json
Le réseau ne change pas : les arrêts, les quais, les quêtes et les sauvegardes gardent leurs repères. L'outil dégage
la route des bus, des taxis et du tram, puis les places où l'on attend, et signale ce qu'une maison neuve gênerait.
Pour poser de nouveaux arrêts : outils/transports/equiper_sud.py.
"""
import json
import os
import sys

from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "transports"))
import equiper_sud as es  # noqa: E402

EQUIPEMENT = ("poteau_bus", "distributeur", "borne_taxi", "panneau_ville")


def places_a_garder(reseau):
    """Là où quelqu'un se tient, ou bien où un objet est planté : [nom, forme]."""
    res = [["poteau " + p[1], Point(p[2], p[3]).buffer(0.9)] for p in reseau["poteaux"]]
    for ligne in ("bus", "bus_sud"):
        res += [["arrêt " + a[0], Point(a[1], a[2]).buffer(1.0)] for a in reseau[ligne]["arrets"]]
    for t in reseau["taxis"]:
        res += [["taxi de " + t[1], Point(g[0], g[1]).buffer(2.4)] for g in t[4]]
        res.append(["borne de " + t[1], Point(t[5][0], t[5][1]).buffer(0.8)])
        res += [["chauffeuse de " + t[1], Point(q[0], q[1]).buffer(1.0)] for q in t[6:7]]
    return res + [["panneau " + p[0], Point(p[1], p[2]).buffer(1.6)] for p in reseau["panneaux"]]


def faire_place(d, places, index, bilan):
    """Ôte les plantes et les clôtures qui sont sur ces places ; vrai si quelque chose a changé."""
    change = False
    for sorte, rayon in (("arbres", 0.4), ("vegetation", 0.5)):
        gardes = [a for a in d[sorte] if not len(index.query(Point(a[0], a[1]).buffer(rayon * a[2]), predicate="intersects"))]
        bilan[sorte] = bilan.get(sorte, 0) + len(d[sorte]) - len(gardes)
        change |= len(gardes) != len(d[sorte])
        d[sorte] = gardes
    gardes = []
    for p in d["prismes"]:
        qui = []
        if p[0] == "b" and p[2] < 2.0 and p[3] > 0.3:
            mur = Polygon(list(zip(p[4][0][0::2], p[4][0][1::2]))).buffer(0)
            qui = index.query(mur, predicate="intersects")
        if not len(qui):
            gardes.append(p)
        elif es.est_une_cloture(p):
            change = True
            bilan["clôtures"] = bilan.get("clôtures", 0) + 1
            reste = mur.difference(unary_union([places[i][1] for i in qui]))
            gardes += [p[:4] + list(es.fr.cv.anneaux_et_triangles(q)) + p[6:8] for q in es.fr.cv.polygones(reste) if q.area > 0.3]
        else:
            gardes.append(p)
            for i in qui:
                pris = places[i][1].intersection(mur).area / places[i][1].area
                if pris > 0.08:
                    print("  mur de %.1f m sur %s (%.0f %%), vers %s" % (p[3], places[i][0], 100 * pris, [round(c) for c in mur.centroid.coords[0]]))
    d["prismes"] = gardes
    return change


def main():
    ancien, neuf = es.Paquet(sys.argv[1]), es.Paquet(sys.argv[2])
    ville, reseau, trajets = (json.load(open(f, encoding="utf-8")) for f in sys.argv[3:6])
    combien = {}
    for cle in ancien.table["carres"]:
        i, j = (int(v) for v in cle.split("_"))
        vieux = ancien.carre(i, j)["objets"]
        for sorte in EQUIPEMENT:
            if vieux.get(sorte):
                neuf.carre(i, j)["objets"][sorte] = vieux[sorte]
                neuf.change(i, j)
                combien[sorte] = combien.get(sorte, 0) + len(vieux[sorte])
    print("remis en place :", combien)

    rails = [es.LineString(list(zip(l["points"][0::2], l["points"][1::2]))) for l in reseau["tram"]]
    passages = es.balayages(trajets, rails)
    index, retires, murs = STRtree(passages), {}, []
    places = places_a_garder(reseau)
    index_places, bilan = STRtree([p[1] for p in places]), {}
    carres = {es.fs.carre_de(g.centroid.x, g.centroid.y) for g in passages}
    carres |= {es.fs.carre_de(p[1].centroid.x + a, p[1].centroid.y + b) for p in places for a in (-3, 3) for b in (-3, 3)}
    for i, j in sorted(carres):
        d = neuf.carre(i, j)
        if d and (es.degager(d, "%d_%d" % (i, j), passages, index, retires, murs) | faire_place(d, places, index_places, bilan)):
            neuf.change(i, j)
    es.degager(ville, "centre", passages, index, retires, murs)
    faire_place(ville, places, index_places, bilan)
    print("retirés de la route :", retires)
    print("retirés des arrêts :", bilan)
    print("murs accrochés :", len(murs))
    for m in murs:
        print("  ", m)
    neuf.ecrire(sys.argv[6])
    with open(sys.argv[7], "w", encoding="utf-8") as f:
        json.dump(ville, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
