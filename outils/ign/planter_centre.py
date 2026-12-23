"""Remplace les arbres et les buissons du centre par les vrais, et borde ses jardins de leurs vrais murs et haies.

Utilisation : python3 outils/ign/planter_centre.py centre_a_plat.json dossier_ign sortie.json
À lancer après refaire_centre.py. Rien ne se pose sur une rue, dans un mur, devant une porte, ni là où l'on marche.
"""
import json
import math
import os
import sys

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import linemerge, unary_union
from shapely.strtree import STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import construire_ville as cv  # noqa: E402
import planter  # noqa: E402

BALLAST = 0xBDB1A2
RAYONS = {"voiture_garee": 2.3, "terrasse": 1.8, "abribus": 2.0, "statue": 1.4, "fontaine": 1.2, "lampadaire": 0.5, "potelet": 0.35}


def forme(p):
    a = p[4]
    return Polygon(list(zip(a[0][0::2], a[0][1::2])), [list(zip(b[0::2], b[1::2])) for b in a[1:]]).buffer(0)


def dalles(g, cote=60.0):
    """Une grande nappe, en carrés : on ne regarde jamais que les plus proches."""
    x0, z0, x1, z1 = g.bounds
    return [q for x in np.arange(x0, x1, cote) for z in np.arange(z0, z1, cote) for q in cv.polygones(g.intersection(box(x, z, x + cote, z + cote)))]


def lignes(liste):
    return [LineString(list(zip(l[0::2], l[1::2]))) for l in liste if len(l) >= 4]


def main():
    source, ign, sortie = sys.argv[1:4]
    d = json.load(open(source, encoding="utf-8"))
    murs, sols = [], []
    for p in d["prismes"]:
        if p[0] == "b" and p[2] < 0.5 and p[3] > 0.3:
            murs.append(forme(p))
        elif p[0] == "e" or (p[0] == "s" and (p[6] & cv.STYLE_ROUTE or p[1] == BALLAST)):
            sols.append(forme(p))
    chaussees = [q for g in cv.polygones(unary_union(sols).buffer(0.3)) for q in dalles(g)]
    rails = [l.buffer(1.9) for l in lignes(d["lignes"]["tram"])]
    objets = [Point(o[0], o[1]).buffer(RAYONS.get(sorte, 0.7)) for sorte, liste in d["objets"].items() for o in liste]
    abris = [Polygon(list(zip(a["contour"][0::2], a["contour"][1::2]))).buffer(0.3) for a in d["auvents"]]
    portes = [Point(e["x"], e["z"]).buffer(3.4) for e in d["interieurs"]]
    marches = lignes(d["lignes"]["pieton"])
    communs = chaussees + rails + objets + abris + portes

    # Les murs et les haies des jardins.
    x0, z0, x1, z1 = -790.0, -610.0, 790.0, 850.0
    zone = box(x0, z0, x1, z1)
    gene = planter.Obstacles([g.buffer(0.08) for g in murs] + communs + [l.buffer(0.9) for l in marches])
    lots, pris = {}, set()
    pieces = [(LineString([(m[0], m[1]), (m[2], m[3])]), int(m[4]), float(m[5])) for m in np.load(os.path.join(ign, "clotures.npz"))["murs"].astype(float) if m[4]]
    for l, sorte, h in sorted(pieces, key=lambda c: -c[0].length):
        m = l.interpolate(0.5, normalized=True)
        if not zone.contains(m) or l.length < (1.6 if sorte == 2 else 0.8):
            continue
        cases = [(round(p.x), round(p.y)) for p in (l.interpolate(t) for t in np.arange(0.5, l.length, 1.0))] or [(round(m.x), round(m.y))]
        if sum(q in pris for q in cases) > 0.5 * len(cases):
            continue
        pris.update((x + a, z + b) for x, z in cases for a in (-1, 0, 1) for b in (-1, 0, 1) if a == 0 or b == 0)
        g = cv.h32("%d %d" % (m.x // 30, m.y // 30))
        lots.setdefault((sorte, round(min(h, 3.0) * 2.5) / 2.5, g % 4), []).append(gene.degager(l))
    s, haies = cv.Sortie(), []
    for (sorte, h, g), liste in sorted(lots.items()):
        u = unary_union([l for l in liste if not l.is_empty])
        u = linemerge(u) if u.geom_type == "MultiLineString" else u
        for l in getattr(u, "geoms", [u]):
            if l.geom_type != "LineString" or l.length < 1.0:
                continue
            l = l.simplify(0.12)
            if sorte == 1:
                haies.append(l)
                s.prisme("b", cv.HAIES[g], 0, max(h, 0.8), l.buffer(0.42, cap_style="flat", join_style="mitre"), simplifier=0)
            else:
                s.prisme("b", 0xE6DCC8 if g else 0xF0E8D6, 0, min(max(h, 0.6), 2.6), l.buffer(0.15, cap_style="flat", join_style="mitre"), simplifier=0)
    murs += [forme(p) for p in s.prismes]
    d["prismes"] += s.prismes

    # Les arbres, puis les buissons.
    durs = planter.Obstacles([g.buffer(0.5) for g in murs] + communs)
    p = planter.Planteur(os.path.join(ign, "arbres.npz"))
    avant = len(d["arbres"]), len(d["vegetation"])
    d["arbres"] = p.poser(p.dans(x0, z0, x1, z1), durs, planter.Obstacles([l.buffer(0.75, quad_segs=2) for l in marches]))
    pieds = STRtree([Point(a[0], a[1]) for a in d["arbres"]])
    gene = planter.Obstacles([g.buffer(0.9) for g in murs] + communs + [l.buffer(0.9) for l in marches])
    plantes = [v for v in d["vegetation"] if v[3] >= 3]                          # les fleurs restent
    vrais = [[round(x, 2), round(z, 2), round(min(max(h / 1.05, 0.8), 2.1), 2), int(abs(x * 5) * 7919 + abs(z * 5) * 104729) % 3] for x, z, h in p.buissons(x0, z0, x1, z1)]
    libres = ~gene.dedans([(v[0], v[1]) for v in vrais])
    d["vegetation"] = plantes + [v for v, l in zip(vrais, libres) if l and not len(pieds.query(Point(v[0], v[1]), predicate="dwithin", distance=0.8))]
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print("murs et haies", len(s.prismes), "dont", len(haies), "haies ; arbres", avant[0], "→", len(d["arbres"]), "; buissons", avant[1], "→", len(d["vegetation"]))


if __name__ == "__main__":
    main()
