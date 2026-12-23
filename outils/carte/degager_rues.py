"""Rend leur passage aux rues que la marche a trouvées fermées (verifier_rues.gd) : une mare posée sur la chaussée, une
voiture garée en travers.

    python3 degager_rues.py centre.json sud.bin segments.json[,…] centre_sortie.json sud_sortie.bin

Se place après les terrasses (outils/commerces/poser_terrasses.py) et avant poser_ville.py. Une rue qui traverse l'eau sur un
vrai pont a son tablier : elle n'est pas touchée.
"""
import json
import math
import os
import sys

import shapely
from shapely.ops import unary_union
from shapely.strtree import STRtree

ICI = os.path.dirname(os.path.abspath(__file__))
for d in ("", "../relief", "../transports", ".."):
    sys.path.insert(0, os.path.join(ICI, d))
import equiper_sud as es  # noqa: E402
import peindre_carte as pc  # noqa: E402
import plat  # noqa: E402
import poser_ville  # noqa: E402

ROULANTES = ("primary", "secondary", "tertiary", "residential", "living_street", "unclassified", "service", "pedestrian")
TROTTOIR = 1.6


def main():
    centre, sud, segments, centre_sortie, sud_sortie = sys.argv[1:6]
    ville, paquet = json.load(open(centre, encoding="utf-8")), es.Paquet(sud)
    lieux = {"centre": ville}
    for cle in paquet.table["carres"]:
        lieux[cle] = paquet.carre(*(int(v) for v in cle.split("_")))

    def change(lieu):
        if lieu != "centre":
            paquet.change(*(int(v) for v in lieu.split("_")))

    # L'eau sur la chaussée, là où aucun tablier ne passe au-dessus.
    eaux, rues, ponts = [], [], []
    for lieu, d in lieux.items():
        for p in d["prismes"]:
            if p[0] == "e":
                eaux.append(plat.polygone(p[4]).buffer(0.05))
            elif p[0] == "s" and p[1] in plat.CHAUSSEE:
                rues.append(plat.polygone(p[4]))
            elif p[0] == "s" and p[1] == plat.TABLIER or p[0] == "b" and p[2] < 0 and p[3] < 3:
                ponts.append(plat.polygone(p[4]))
    rues = unary_union(rues)
    noye = unary_union(eaux).intersection(rues).difference(unary_union(ponts).buffer(0.5))
    chaussees = [rues.intersection(g.buffer(14)).buffer(TROTTOIR, join_style="mitre") for g in plat.morceaux(noye) if g.area > 4]
    sec = unary_union(chaussees)
    print("eau retirée de", len(chaussees), "chaussées :", [(round(g.centroid.x), round(g.centroid.y)) for g in chaussees])
    for lieu, d in lieux.items():
        neufs, touche = [], False
        for p in d["prismes"]:
            g = plat.polygone(p[4]) if p[0] in "ex" and p[3] < 59 else None
            if g is None or not g.intersects(sec):
                neufs.append(p)
                continue
            touche = True
            for m in plat.morceaux(g.difference(sec)):
                if m.area > 1.0:
                    m = shapely.geometry.polygon.orient(m, 1.0)
                    anneaux = [[round(float(v), 2) for xy in a.coords[:-1] for v in xy] for a in (m.exterior, *m.interiors)]
                    neufs.append([*p[:4], anneaux, poser_ville.en_triangles(anneaux), *p[6:]])
        if touche:
            d["prismes"][:] = neufs
            change(lieu)

    # Les voitures garées à cheval sur l'axe d'une rue.
    axes = STRtree([shapely.LineString(p) for k, p, _, sorte in pc.lire_voies(segments.split(",")) if sorte == "road" and k in ROULANTES])
    n = 0
    for lieu, d in lieux.items():
        garees = (d.get("objets") or {}).get("voiture_garee")
        if not garees:
            continue
        bonnes = []
        for v in garees:
            ux, uz = math.sin(v[2]), math.cos(v[2])
            caisse = shapely.Polygon([(v[0] + ux * l * 2.0 + uz * w * 0.8, v[1] + uz * l * 2.0 - ux * w * 0.8) for l, w in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
            if not len(axes.query(caisse, predicate="intersects")):
                bonnes.append(v)
        if len(bonnes) < len(garees):
            n += len(garees) - len(bonnes)
            garees[:] = bonnes
            change(lieu)
    print("voitures retirées :", n)
    paquet.ecrire(sud_sortie)
    with open(centre_sortie, "w", encoding="utf-8") as f:
        json.dump(ville, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
