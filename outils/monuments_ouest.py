"""Les trois maisons du roi René à l'ouest d'Angers : le manoir de Belligan, le couvent de la Baumette et la closerie de Chanzé.

Le plan de l'IGN les connaît, mais le relevé automatique lit mal leurs combles et leurs cours. Leurs murs sont donc posés ici à la
main, d'après trois sources publiques : le contour des bâtiments de l'IGN, le relevé laser (LiDAR HD, un point tous les 25 cm :
hauteur des murs, des faîtes et des terrasses) et, pour Belligan, le plan et les coupes de l'Inventaire (outils/monuments/SOURCES.md).
Fenêtres, lucarnes, tourelle, arcades et contreforts sont sculptés par-dessus par scripts/demeures.gd, dans le même repère.

  corriger(maisons)  remplace leurs bâtiments, avant de calculer les quartiers (fabriquer_sud.py)
  batir(bloc, m)     pose leurs murs et leurs toits
  TERRASSES, PENTES  le sol autour d'elles (relief/fabriquer_terrain.py)
  PONTS_DE_FER       les ponts sans maçonnerie (relief/poser_ville.py)
  niveau_de(g)       le niveau de leur rez-de-chaussée (relief/poser_ville.py)
  chemins()          les allées qui y mènent

Les niveaux sont ceux du jeu : zéro à 15,5 m au-dessus de la mer, comme l'eau de la Maine."""
import math
import os
import sys

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ign"))
import construire_ville as cv  # noqa: E402
from releve import PANS, PLAT, Corps  # noqa: E402

r2 = cv.r2
SCHISTE, SCHISTE_CLAIR, ENDUIT = 0x9A8C7C, 0xA5978A, 0xCFC7B8
ARDOISE_VIEILLE, ARDOISE = 0x626472, 0x515E7C


class Volume:
    """Un corps de bâtiment : son contour, le niveau de son sol, la hauteur de ses murs et de son comble."""

    def __init__(self, contour, niveau, murs, comble=0.0, pignons=False, famille=cv.MOELLON, couleur=SCHISTE, aveugle=False,
                 toit=ARDOISE_VIEILLE, appentis=None, bas=0.0):
        self.poly = Polygon(contour).buffer(0)
        self.niveau, self.murs, self.comble, self.pignons = niveau, murs, comble, pignons
        self.famille, self.couleur, self.aveugle, self.toit = famille, couleur, aveugle, toit
        self.appentis = appentis          # un toit à une seule pente : (deux coins du bas, deux coins du haut)
        self.bas = bas                    # le pied des murs ; égal à leur hauteur : rien qu'un toit


# --- Belligan : un logis de deux salles par étage, deux ailes basses -------------------------------
# La façade à la tourelle regarde l'ouest. Dehors 9,2 m sur 17,4 (18,1 sur le plan de l'Inventaire) ; égout à 8,2 m, faîte à 15,2 m.
BELLIGAN = 6.1
LOGIS = [(-2472.4, 3501.8), (-2473.8, 3519.1), (-2464.7, 3519.8), (-2463.3, 3502.5)]
VOLUMES_BELLIGAN = [
    Volume(LOGIS, BELLIGAN, 8.2, 7.0, True, aveugle=True, toit=ARDOISE),
    Volume([(-2467.8, 3519.6), (-2468.0, 3523.0), (-2463.1, 3523.7), (-2462.4, 3516.6), (-2464.45, 3516.3), (-2464.7, 3519.8)], BELLIGAN, 5.4, 3.0, True, aveugle=True),
    Volume([(-2463.3, 3502.5), (-2463.6, 3506.6), (-2447.6, 3509.0), (-2447.1, 3505.2)], BELLIGAN, 2.5, 1.2),
    Volume([(-2447.1, 3505.2), (-2447.7, 3509.2), (-2439.0, 3510.6), (-2438.3, 3506.8)], BELLIGAN, 2.7, 1.7, True),
]

# --- La Baumette : une église sur le roc, trois ailes et un mur autour d'un cloître carré ---------------
# Les niveaux viennent du relevé laser : la cour à 9,4 m, l'allée du sud à 15 m, le jardin d'en haut à 19 m, la terrasse de l'est à 7,4 m.
COUR = 9.4
CLOITRE = [(-2384.3, 2196.5), (-2380.1, 2179.7), (-2360.4, 2188.5), (-2364.0, 2196.9), (-2367.8, 2205.9), (-2381.9, 2197.9)]
GALERIE = 2.9                     # la largeur des galeries
EGLISE = [(-2344.6, 2185.5), (-2349.51, 2193.52), (-2373.39, 2178.9), (-2368.48, 2170.88)]


def carre_du_cloitre():
    """Le jardin, entre les galeries : ses quatre coins (sud-ouest, nord-ouest, nord-est, sud-est)."""
    a, b, c, _, d, e = CLOITRE
    cotes = [(a, b), (b, c), (c, d), (d, e)]
    droites = []
    for p, q in cotes:
        l = math.dist(p, q)
        ux, uz = (q[0] - p[0]) / l, (q[1] - p[1]) / l
        droites.append((p[0] - uz * GALERIE, p[1] + ux * GALERIE, ux, uz))       # l'intérieur est à droite, en tournant
    res = []
    for k in range(4):
        x1, z1, u1, v1 = droites[k - 1]
        x2, z2, u2, v2 = droites[k]
        t = ((x2 - x1) * v2 - (z2 - z1) * u2) / (u1 * v2 - v1 * u2)
        res.append((x1 + u1 * t, z1 + v1 * t))
    return res


CARRE = carre_du_cloitre()


def galeries():
    """Les quatre toits des galeries, chacun appuyé à son mur, et le dallage dessous : à cinq centimètres du sol où le roi marche."""
    a, b, c, _, d, e = CLOITRE
    dehors, res = [a, b, c, d], []
    for k, ((p, q), couleur) in enumerate(zip(((a, b), (b, c), (c, d), (d, e)), (ARDOISE_VIEILLE,) * 4)):
        i, j = CARRE[k], CARRE[(k + 1) % 4]
        # L'égout déborde un peu au-dessus du jardin.
        l = math.dist(i, j)
        nx, nz = -(j[1] - i[1]) / l * 0.3, (j[0] - i[0]) / l * 0.3
        appentis = (((i[0] + nx, i[1] + nz), (j[0] + nx, j[1] + nz)), (q, p), 4.15, 1.3)
        res.append(Volume([p, q, j, i], COUR - 0.15, 0.1, couleur=0xC9BEA8, appentis=appentis, toit=couleur))
    return res


def parterres():
    """Les quatre carrés du jardin, bordés de buis, autour du puits."""
    sw, nw, ne, se = CARRE

    def ici(s, t):
        return tuple((1 - s) * ((1 - t) * sw[k] + t * nw[k]) + s * ((1 - t) * se[k] + t * ne[k]) for k in (0, 1))
    carres = [Polygon([ici(s0, t0), ici(s0, t1), ici(s1, t1), ici(s1, t0)]) for s0, s1 in ((0.09, 0.38), (0.62, 0.91)) for t0, t1 in ((0.09, 0.38), (0.62, 0.91))]
    return [c.difference(c.buffer(-0.45, join_style="mitre")) for c in carres]


VOLUMES_BAUMETTE = [
    Volume(EGLISE, COUR, 8.4, 6.8, True, aveugle=True, toit=ARDOISE),
    Volume([(-2385.7, 2168.3), (-2392.8, 2194.8), (-2384.3, 2196.5), (-2377.4, 2170.4)], 9.6, 7.4, 3.8),
    Volume([(-2377.4, 2170.4), (-2379.8, 2179.7), (-2373.6, 2178.8), (-2368.5, 2170.9), (-2374.6, 2169.4)], COUR, 7.8, 3.0),
    Volume([(-2380.1, 2179.7), (-2360.4, 2188.5), (-2360.0, 2187.1), (-2373.6, 2178.8)], COUR, 6.9, aveugle=True,
           appentis=(((-2380.1, 2179.7), (-2360.4, 2188.5)), ((-2360.0, 2187.1), (-2373.6, 2178.8)), 6.9, 1.2)),
    Volume([(-2360.4, 2188.5), (-2364.0, 2196.9), (-2356.8, 2201.1), (-2352.6, 2191.7), (-2360.0, 2187.2)], COUR, 7.5, 4.2),
    Volume([(-2364.0, 2196.9), (-2367.8, 2205.9), (-2367.2, 2206.2), (-2363.4, 2197.2)], COUR, 5.6, aveugle=True),
    Volume([(-2381.9, 2197.9), (-2396.2, 2217.7), (-2389.9, 2224.0), (-2375.0, 2202.2)], 15.6, 6.6, 2.7, True),
    Volume([(-2375.0, 2202.2), (-2378.0, 2206.9), (-2362.7, 2215.0), (-2359.7, 2210.2)], 19.0, 5.6, 2.6, True),
    # Le coin du sud-est, là où le cloître s'enfonce dans la colline : un pan coupé retient la terre.
    Volume([(-2367.17, 2204.4), (-2370.1, 2204.6), (-2367.8, 2205.9)], COUR, 4.7, aveugle=True),
] + galeries()

# --- Chanzé : deux corps de logis accolés, et le cellier de l'autre côté de la cour ------------------
CHANZE = 3.4
CELLIER = 4.2
VOLUMES_CHANZE = [
    Volume([(-2454.4, 2235.2), (-2455.9, 2242.9), (-2442.4, 2245.5), (-2440.9, 2237.6)], CHANZE, 5.4, 2.9, True, famille=cv.CREPI, couleur=ENDUIT, toit=ARDOISE),
    Volume([(-2452.6, 2227.6), (-2454.4, 2235.2), (-2440.9, 2237.6), (-2439.4, 2230.2)], CHANZE, 5.3, 2.4, True, famille=cv.CREPI, couleur=ENDUIT, toit=ARDOISE),
    Volume([(-2430.5, 2228.6), (-2434.0, 2234.2), (-2419.6, 2243.2), (-2416.1, 2237.6)], CELLIER, 3.1, 3.2, True, couleur=0x8E8070, aveugle=True),
]

LIEUX = {
    # nom : (l'emprise où tout bâtiment du plan laisse la place, ses volumes)
    "belligan": (Polygon([(-2480, 3499), (-2436, 3504), (-2438, 3512), (-2462, 3512), (-2461, 3525), (-2470, 3525), (-2480, 3520)]), VOLUMES_BELLIGAN),
    "baumette": (Polygon([(-2396, 2166), (-2342, 2166), (-2342, 2196), (-2357, 2212), (-2362, 2217), (-2388, 2226), (-2399, 2218)]), VOLUMES_BAUMETTE),
    "chanze": (Polygon([(-2460, 2223), (-2436, 2223), (-2413, 2234), (-2417, 2246), (-2460, 2248)]), VOLUMES_CHANZE),
}

# Pas de clôture du plan contre leurs murs : elle y ferait une planche, puisque le contour refait ici n'est pas tout à fait le sien.
ECARTS = unary_union([v.poly.buffer(1.5, join_style="mitre") for _, volumes in LIEUX.values() for v in volumes])

# Le sol : [contour, niveau]. La grille du relief n'a qu'un point tous les cinq mètres : entre deux terrasses, un talus de roc.
TERRASSES = [
    ([(-2393, 2195), (-2386, 2168.5), (-2381.5, 2176), (-2358, 2186), (-2366, 2207.5), (-2386, 2198)], 9.3),        # le cloître et ses ailes
    ([(-2411, 2169.6), (-2388, 2169.6), (-2393, 2194), (-2411, 2183)], 9.6),                                          # le jardin de l'ouest
    ([(-2424, 2167), (-2412, 2169), (-2412, 2183), (-2424, 2189)], 10.6),                                           # le bastion sur la Maine
    ([(-2414, 2187.5), (-2398, 2199), (-2404, 2212), (-2420, 2199)], 15.1),                                         # le jardin d'en haut, à l'ouest
    ([(-2356, 2166), (-2350, 2164.5), (-2324, 2178), (-2327, 2189), (-2344, 2186), (-2357, 2178)], 7.4),             # la terrasse de l'est
    ([(-2385, 2214), (-2377, 2209), (-2361, 2217), (-2353, 2231), (-2372, 2240), (-2387, 2226)], 19.0),              # le jardin du sud
    ([(-2363, 2209), (-2357, 2203), (-2350, 2194), (-2340, 2192.5), (-2346, 2204)], 12.2),                           # l'allée derrière l'aile de l'est
    # Trois points de la grille, sous les murs du cloître : sans eux la colline entrait dans les galeries.
    ([(-2376, 2204), (-2374, 2204), (-2374, 2206), (-2376, 2206)], 9.3),
    ([(-2361, 2194), (-2359, 2194), (-2359, 2196), (-2361, 2196)], 9.3),
    ([(-2361, 2199), (-2359, 2199), (-2359, 2201), (-2361, 2201)], 9.6),
    ([(-2424, 2158), (-2331, 2158), (-2331, 2166), (-2357, 2163), (-2372, 2166), (-2412, 2166)], 3.1),              # le quai, au ras de l'eau
    ([(-2483, 3503), (-2436, 3508), (-2438, 3520), (-2484, 3521)], 6.1),                                             # la cour de Belligan
]
# Une pente régulière : (d'ici, niveau), (à là, niveau), demi-largeur. L'allée de la Baumette descend jusqu'à la porte du cloître.
# Et le tablier du pont de Pruniers, droit d'une rive à l'autre : le relevé ne connaît que l'eau qui passe dessous.
PENTES = [((-2394.6, 2213.0), 15.0, (-2383.0, 2197.0), 9.3, 2.6), ((-3102.8, 2879.8), 9.1, (-2954.8, 2943.2), 8.0, 7.0)]
# Les ponts de fer n'ont ni arches ni parapets de pierre : d'une rive à l'autre, et leurs piles dans l'eau. Leur treillis se dessine dans
# le jeu (scripts/demeures.gd). Celui de Pruniers : trois travées de cinquante mètres, bâti en 1908 pour le train du Petit Anjou.
PONTS_DE_FER = [(LineString([(-3100.0, 2881.0), (-2960.0, 2941.0)]), [(-3053.3, 2901.0), (-3006.7, 2921.0)])]


def pont_de_fer(g, pres=3.0):
    """Le pont de fer qui passe ici, s'il y en a un : [son axe, ses piles]."""
    return next((p for p in PONTS_DE_FER if p[0].distance(g) < pres), None)


def chemins():
    """Les allées qui mènent aux portes : elles se dessinent et se règlent comme les sentiers du plan."""
    lignes = [
        [(-2395.8, 2223.2), (-2398.0, 2217.5), (-2394.6, 2213.0), (-2383.0, 2197.0), (-2381.4, 2194.4)],
        [(-2450.5, 3514.8), (-2456.0, 3513.3), (-2462.4, 3511.3)],
    ]
    return [{"g": LineString(l), "subtype": "road", "class": "footway", "id": "demeure%d" % k, "names": {}} for k, l in enumerate(lignes)]


def corriger(maisons):
    """Retire les bâtiments du plan là où sont nos trois maisons, et met les nôtres à la place."""
    res = [m for m in maisons if not any(tour.contains(m["g"].centroid) for tour, _ in LIEUX.values())]
    retires = len(maisons) - len(res)
    for nom, (_, volumes) in LIEUX.items():
        for k, v in enumerate(volumes):
            corps = Corps(v.poly, v.murs, v.comble, PANS if v.comble else PLAT, v.pignons)
            res.append({"g": v.poly, "fiche": {}, "classe": "", "nom": "", "graine": 4000 + 97 * k, "serre": False, "eglise": False, "volumes": [corps],
                        "facade": (v.famille, v.couleur, False, False), "maison": False, "demeure": (nom, k)})
    print("maisons du roi :", retires, "bâtiments du plan refaits en", sum(len(v) for _, v in LIEUX.values()), "volumes")
    return res


def batir(bloc, m):
    """Pose les murs et le toit d'un volume."""
    from batir import toits_du_volume
    nom, k = m["demeure"]
    v, s = LIEUX[nom][1][k], bloc.s
    if v.appentis:
        (a, b), (c, d), bas, monte = v.appentis
        if v.murs > 0.5:
            bloc.murs(m["numeros"][0], v.poly, v.couleur, 0, v.murs, cv.STYLE_FENETRES, v.famille, sans_dessus=True)
            s.prismes[-1][8] = [1] * len(s.prismes[-1][8])
        else:
            s.prisme("b", v.couleur, 0, v.murs, v.poly, simplifier=0)
        coins = [a, b, c, d]
        sommets = [w for p, h in zip(coins + [c, d], (0, 0, monte, monte, 0, 0)) for w in (r2(p[0]), r2(p[1]), h)]
        bloc.toitures.append([v.toit, v.couleur, bas, 4, sommets, [0, 1, 2, 0, 2, 3], [1, 2, 4, 0, 3, 5], 7, 0])
        return
    if (nom, k) == ("baumette", 0):
        for haie in parterres():
            s.prisme("b", cv.HAIES[0], 0, 0.6, haie, simplifier=0)
    toits = toits_du_volume(v.poly, v.murs, v.comble, 11, v.pignons) if v.comble else None
    bloc.murs(m["numeros"][0], v.poly, v.couleur, 0, v.murs, cv.STYLE_FENETRES, v.famille, sans_dessus=bool(toits))
    if v.aveugle:
        s.prismes[-1][8] = [1] * len(s.prismes[-1][8])
    for t, _ in toits or []:
        bloc.toitures.append([v.toit, v.couleur] + t + [0])
    bloc.silhouette(v.poly, v.murs, v.comble, v.couleur, v.toit)


def niveau_de(g):
    """Le niveau du sol d'un volume de ces maisons, ou None pour tous les autres bâtiments."""
    c = g.centroid
    for tour, volumes in LIEUX.values():
        if tour.contains(c):
            pareils = [v for v in volumes if v.poly.intersection(g).area > 0.9 * max(v.poly.area, g.area)]
            return pareils[0].niveau if pareils else None
    return None


if __name__ == "__main__":
    print("le carré du cloître (scripts/demeures.gd) :", [(round(x, 2), round(z, 2)) for x, z in CARRE])
    for nom, (tour, volumes) in LIEUX.items():
        print(nom, [(round(v.poly.area), v.niveau, round(v.niveau + v.murs + v.comble, 1)) for v in volumes], all(tour.contains(Point(v.poly.centroid)) for v in volumes))
