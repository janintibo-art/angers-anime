"""Remet la Maison d'Adam à sa vraie place : au coin de la place Sainte-Croix et de la rue Montault.

Le plan de l'IGN n'y connaît qu'un immeuble à volets et deux appentis ; depuis la v37, la maison sculptée du jeu habillait par
erreur un immeuble de la rue de l'Aiguillerie, soixante mètres plus loin. Ici se posent ses deux volumes, d'après la parcelle du
cadastre et les hauteurs du dossier de l'Inventaire (outils/monuments/SOURCES.md) : la grande maison, et sa voisine plus basse du
17 rue Montault. Leurs pans de bois et leurs toits se sculptent par-dessus (scripts/maison_adam.gd).

python3 outils/ign/maison_adam.py centre.json     (ville à plat ou posée sur le relief ; deux passages font comme un)"""
import json
import sys

from shapely.geometry import Point, Polygon

# La parcelle entière, puis les deux maisons ; le sol du rez-de-chaussée est aussi écrit dans scripts/maison_adam.gd.
PARCELLE = [(145.81, 21.23), (145.4, 21.68), (138.39, 17.12), (142.94, 4.09), (153.31, 9.95), (155.77, 11.34), (154.33, 14.0), (153.77, 15.03),
            (151.2, 13.6), (149.9, 12.88), (145.88, 20.81)]
MAISON = [(138.39, 17.12), (145.55, 21.5), (149.9, 12.88), (141.65, 7.77)]
VOISINE = [(141.65, 7.77), (149.9, 12.88), (151.2, 13.6), (153.31, 9.95), (142.94, 4.09)]
SOL = 24.75
HAUT_MAISON, HAUT_VOISINE = 12.2, 10.3
TORCHIS, ARDOISE = 0xEFDDB8, 0x515E7C
MARQUE = "adam"


def contour(p):
    r = p[4][0]
    return Polygon(list(zip(r[0::2], r[1::2]))).buffer(0)


def sens(points):
    """Les anneaux du jeu tournent tous dans le même sens (celui qui met le dehors du bon côté)."""
    aire = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
    return points if aire > 0 else points[::-1]


def volume(points, haut, triangles, pose):
    r = [round(v, 2) for q in sens(points) for v in q]
    p = ["b", TORCHIS, 0.0, haut, [r], triangles, 0, 0, []]
    return p + [SOL] if pose else p


def pour_la_carte(d):
    """Les toits des deux maisons, pour la carte du livre (carte/fabriquer_carte.py, qui lit la ville à plat) : dans la ville, le jeu
    les sculpte lui-même."""
    if not any(p[0] == "b" and p[1] == TORCHIS and p[3] == HAUT_MAISON for p in d["prismes"]):
        return []

    def batiere(a, b_, c, e, haut, faite):
        """Un toit à deux pentes : les pignons sont sur a-b et sur c-e."""
        coins = [(*a, 0.0), (*b_, 0.0), (*c, 0.0), (*e, 0.0)]
        for u, v in ((a, b_), (c, e)):
            coins.append(((u[0] + v[0]) / 2, (u[1] + v[1]) / 2, faite - haut))
        return [ARDOISE, TORCHIS, haut, 4, [round(v, 2) for q in coins for v in q], [1, 2, 5, 1, 5, 4, 3, 0, 4, 3, 4, 5], [0, 1, 4, 2, 3, 5]]

    return [batiere(MAISON[0], MAISON[1], MAISON[2], MAISON[3], HAUT_MAISON, 20.2),
            batiere(VOISINE[4], VOISINE[0], VOISINE[2], VOISINE[3], HAUT_VOISINE, 14.6)]


def main():
    chemin = sys.argv[1]
    d = json.load(open(chemin, encoding="utf-8"))
    ici = Polygon(PARCELLE).buffer(0.4)
    # Le niveau du rez-de-chaussée n'est écrit dans les volumes qu'une fois la ville posée sur le relief.
    pose = any(p[0] == "b" and len(p) > 9 and isinstance(p[9], (int, float)) for p in d["prismes"])
    avant = [len(d[k]) for k in ("prismes", "toitures", "cheminees")]

    def a_enlever(p):
        g = contour(p)
        return p[0] == "b" and g.area > 5.0 and g.intersection(ici).area > 0.6 * g.area

    rang = next(i for i, p in enumerate(d["prismes"]) if a_enlever(p))
    d["prismes"] = [p for p in d["prismes"] if not a_enlever(p)]
    d["prismes"][rang:rang] = [volume(MAISON, HAUT_MAISON, [0, 1, 2, 0, 2, 3], pose), volume(VOISINE, HAUT_VOISINE, [0, 1, 4, 1, 3, 4, 1, 2, 3], pose)]

    def dedans(sommets):
        points = [Point(sommets[k], sommets[k + 1]) for k in range(0, len(sommets), 3)]
        return sum(ici.contains(q) for q in points) > 0.5 * len(points)

    d["toitures"] = [t for t in d["toitures"] if not dedans(t[4])]
    d["cheminees"] = [c for c in d["cheminees"] if not ici.contains(Point(c[0], c[1]))]
    print("Maison d'Adam :", " ; ".join("%s %d -> %d" % (k, n, len(d[k])) for k, n in zip(("volumes", "toits", "cheminées"), avant)
                                        for k in [{"volumes": "prismes", "toits": "toitures", "cheminées": "cheminees"}[k]]))
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
