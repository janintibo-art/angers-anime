"""Corrige à la main l'allure de quelques bâtiments du centre que le plan de l'IGN date mal.

Le plan de l'IGN dit que l'ancien palais des évêques est un « résidentiel » apparu en 1973 : la carte en faisait un immeuble à
balcons, avec du linge aux fenêtres. Et l'ancien hôtel de ville de la place Louis-Imbach (le Muséum) avait des volets mauves.
Tous deux prennent ici la façade des grands bâtiments de pierre, de l'époque la plus ancienne.

python3 outils/ign/allures.py donnees/angers_centre.json     (à refaire après refaire_centre.py ; deux passages font comme un)"""
import json
import os
import sys

from shapely.geometry import Point, Polygon

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import construire_ville as cv  # noqa: E402

PIERRE = 0xEDE4D0
# Le tour de chaque bâtiment, élargi d'un mètre ou deux : tout volume dont le milieu tombe dedans en fait partie.
BATIMENTS = {
    "l'ancien palais des évêques": [(99.0, -27.6), (114.0, -10.5), (141.5, -30.0), (145.5, -37.5), (139.5, -44.5), (127.0, -57.5), (135.0, -72.4), (125.0, -81.0), (101.5, -59.0), (113.0, -47.0)],
    "l'ancien hôtel de ville (Muséum)": [(692.5, -337.5), (714.5, -392.5), (691.0, -402.5), (671.5, -407.0), (640.5, -362.0), (659.5, -353.0), (675.0, -345.5)],
}


def main():
    chemin = sys.argv[1]
    d = json.load(open(chemin, encoding="utf-8"))
    for nom, tour in BATIMENTS.items():
        ici = Polygon(tour)
        n = 0
        for p in d["prismes"]:
            if p[0] != "b" or len(p) < 8 or not p[6] & cv.STYLE_FENETRES:
                continue
            r = p[4][0]
            g = Polygon([(r[k], r[k + 1]) for k in range(0, len(r), 2)]).buffer(0)
            if g.is_empty or not ici.contains(Point(g.centroid)):
                continue
            p[1], p[7] = PIERRE, cv.MONUMENTAL
            n += 1
        print(nom, ":", n, "volumes")
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
