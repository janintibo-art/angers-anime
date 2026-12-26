"""Les morceaux de la carte, et ce que chaque outil doit en lire. Le centre est à part (construire_ville.py).

    ANGERS_ZONE=ouest python3 outils/fabriquer_sud.py …        # sans rien dire : le sud, de la gare à Mûrs-Érigné (v35, v39)

Tout est rangé par carrés de 320 m, comptés depuis (-1440, 850) : ce point ne bouge plus, et les carrés de l'ouest ont des
numéros négatifs. Un nouveau morceau s'ajoute sans rien changer à ceux d'avant.
"""
import os

from shapely.geometry import Point, box
from shapely.ops import unary_union

COTE = 320.0
X0, Z0 = -1440.0, 850.0
CENTRE = box(-790.12, -610.22, 790.12, 850.0)      # déjà construit : donnees/angers_centre.json
ZONE = os.environ.get("ANGERS_ZONE", "sud")

SUD = {(i, j) for i in range(14) for j in range(24)}
# L'ouest (v56) : la Maine de l'aval du château à Belligan, le parc Balzac, le lac de Maine et la Baumette. Les trois carrés
# de la colonne 2 n'ont que dix mètres de large : la bande qui restait entre cette grille et le bord du centre.
OUEST = {(i, j) for i in range(-6, 0) for j in range(-3, 10)} | {(i, j) for i in range(3) for j in (-3, -2, -1)}

ZONES = {
    "sud": {
        "carres": SUD, "faits": set(),
        "tableaux": (-1500.0, -700.0, 3100.0, 8600.0),              # l'étendue du relevé laser et de la photo, en mètres du jeu
        "ign": (-0.5870, -0.5040, 47.3845, 47.4815),                # ouest, est, sud, nord, en degrés : la région et sa marge
        "horizon": (-0.5965, -0.4940, 47.3790, 47.4950),            # et jusqu'aux dernières silhouettes
        "lointains": {(i, j) for i in range(-5, 19) for j in range(-11, 29)},
        "terrain": (-1600.0, -800.0, 960, 1920),                    # la grille d'altitudes : son coin, ses cases de 5 m
    },
    "ouest": {
        "carres": OUEST, "faits": SUD,
        "tableaux": (-3600.0, -350.0, -550.0, 4300.0),
        "ign": (-0.6045, -0.5630, 47.4312, 47.4740),
        "horizon": (-0.6225, -0.5630, 47.4100, 47.4955),
        # Les silhouettes neuves, et celles qu'on refait parce que le terrain ou les maisons y ont changé.
        "lointains": {(i, j) for i in range(-11, 0) for j in range(-11, 18)} | {(i, j) for i in range(3) for j in (-3, -2, -1)},
        "terrain": (-3520.0, -800.0, 596, 1088),                    # une fenêtre, que l'on raccorde ensuite à l'ancienne grille
    },
}
# Toute la carte, d'un bord à l'autre, au mètre près : ouest, nord, est, sud.
MONDE = (X0 - 6 * COTE, -610.0, X0 + 14 * COTE, Z0 + 24 * COTE)
# La même chose pour le relief. Son coin reste à un nombre pair de pavés (640 m) de l'ancien : les triangles déjà faits ne bougent pas (rtin.py).
TERRAIN_ENTIER = (-3520.0, -800.0, 1344, 1920)
ICI = ZONES[ZONE]


def boite_du_carre(i, j):
    return box(X0 + i * COTE, Z0 + j * COTE, X0 + (i + 1) * COTE, Z0 + (j + 1) * COTE)


def hors_du_centre(g):
    """Ce qui reste d'une forme une fois le centre ôté : les carrés du sud ne font que le toucher, et restent tels quels."""
    return g.difference(CENTRE) if g.intersection(CENTRE).area > 0.01 else g


def region(carres):
    """La forme de ces carrés, sans le centre."""
    return hors_du_centre(unary_union([boite_du_carre(*c) for c in carres]))


def bords(carres, epais=2.0):
    """Le bout du monde : les murs invisibles qui longent, par le dehors, ces carrés et le centre réunis : [x0, z0, x1, z1]."""
    monde = unary_union([boite_du_carre(*c) for c in carres] + [CENTRE.buffer(0.02, join_style="mitre")])
    res = []
    for a in [monde.exterior, *monde.interiors]:
        pts = list(a.simplify(0.05).coords)
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            x0, x1, z0, z1 = min(xa, xb), max(xa, xb), min(za, zb), max(za, zb)
            if max(x1 - x0, z1 - z0) < 0.5:
                continue
            if x1 - x0 < 0.5:                            # un mur nord-sud : le dehors est à l'ouest ou à l'est
                cote = -1 if monde.contains(Point(x0 + 0.5, (z0 + z1) / 2)) else 1
                res.append([x0 - epais if cote < 0 else x0, z0 - epais, x0 if cote < 0 else x0 + epais, z1 + epais])
            else:
                cote = -1 if monde.contains(Point((x0 + x1) / 2, z0 + 0.5)) else 1
                res.append([x0 - epais, z0 - epais if cote < 0 else z0, x1 + epais, z0 if cote < 0 else z0 + epais])
    return [[round(v, 2) for v in m] for m in res]
