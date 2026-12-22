"""Fabrique les quartiers du sud, de la gare jusqu'à Mûrs-Érigné : donnees/sud.bin.

Utilisation : python3 outils/fabriquer_sud.py dossier_brut donnees/angers_centre.json donnees/sud.bin
Le dossier brut vient de `telecharger_overture.py dossier sud`.
Pour ne refaire que quelques blocs de 640 m : `--garder=dossier` range chaque bloc calculé, et
`--bloc=colonne,rang` (à répéter) ne recalcule que ceux-là, les autres étant relus.
Dépendances : pip install shapely mapbox_earcut numpy compas_cgal zstandard

La région (34 km²) est découpée en carrés de 320 m. Chaque carré est une petite ville au même format
que donnees/angers_centre.json : le jeu (scripts/secteurs.gd) charge ceux qui entourent le joueur et
retire les autres. Plus loin, il montre des silhouettes : une boîte et un toit par bâtiment.

Le fichier : la longueur de la table (4 octets), la table en JSON, puis les carrés compressés (zstd).
"""
import heapq
import json
import math
import os
import pickle
import random
import struct
import sys
from multiprocessing import Pool

import mapbox_earcut as earcut
import numpy as np
import zstandard
from compas_cgal import straight_skeleton_2 as squelette
from shapely import wkt as swkt
from shapely.affinity import rotate
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import linemerge, polygonize, substring, unary_union
from shapely.prepared import prep
from shapely.strtree import STRtree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import construire_ville as cv  # noqa: E402
import monuments_sud as monuments  # noqa: E402

COTE = 320.0
X0, Z0 = -1440.0, 850.0
COLONNES, RANGS = 14, 24
REGION = box(X0, Z0, X0 + COLONNES * COTE, Z0 + RANGS * COTE)
CENTRE = box(-790.12, -610.22, 790.12, 850.0)      # déjà construit : donnees/angers_centre.json
MARGE = 70.0                                       # ce qu'un bloc regarde autour de lui
BLOC = 2                                           # un bloc de calcul fait 2 carrés sur 2
LOIN = 5                                           # carrés de silhouettes au-delà de la région

# --- Couleurs du sol ------------------------------------------------------------------------------
JARDIN = 0x9CCB74
CAMPAGNE = 0xA6CB72
VILLE = 0xC8C3BA                                   # la même que dans le centre
ACTIVITE = 0xBEBAB0
BOIS = 0x6FA850
SABLE = 0xEEDDA8
TERRE = 0xCDB78C
EAU = 0x4FA6DC
GRAVIER = 0xBDB1A2
BETONS = [0xEFE9DC, 0xE6E2DA, 0xF3EDE2, 0xE9DFCF, 0xDDE1E2, 0xF1E4D2]
CHAMPS = [0xE3D08A, 0xB9CF74, 0x93C05C, 0xC9AE82, 0xDCC777, 0xA8C868]
PRES = [0xA2CE6C, 0x98C864, 0xAFD27A]

# Sols, du dessus vers le dessous : chacun s'arrête là où commence celui d'avant.
COUVERTS = [
    ("land_use", {"playground"}, 0xE6CF9C, 0),
    ("land_use", {"flowerbed"}, 0x7FC25A, 0),
    ("infra", {"parking"}, 0x7C8292, cv.STYLE_ROUTE),
    ("land_use", {"plaza", "pedestrian", "schoolyard"}, 0xE4D9C6, cv.STYLE_PAVES),
    ("land_use", {"cemetery"}, 0xC6CFAE, 0),
    ("land_use", {"allotments", "plant_nursery", "greenhouse_horticulture"}, 0xA9C06C, 0),
    ("land_use", {"vineyard"}, 0xC3BE7E, 0),
    ("land_use", {"orchard"}, 0x9CC866, 0),
    ("land_use", {"grass", "garden", "park", "village_green", "recreation_ground", "dog_park", "camp_site", "water_park"}, 0x86C95E, 0),
    ("land", {"scrub", "shrub", "shrubbery", "heath"}, 0x86B858, 0),
    ("land", {"wood", "forest"}, BOIS, 0),
    ("land", {"grass", "grassland", "wetland"}, 0x9ACB66, 0),
    ("land_use", {"meadow"}, PRES, 0),
    ("land_use", {"farmland"}, CHAMPS, 0),
    ("land_use", {"construction", "brownfield", "greenfield", "landfill"}, 0xCDBB98, 0),
    ("land_use", {"school", "education", "college", "kindergarten", "hospital", "university"}, 0xCFC8B6, 0),
    ("land_use", {"industrial", "commercial", "retail", "railway", "works", "farmyard", "military", "military_school"}, ACTIVITE, 0),
]
RUES = {"motorway", "trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street"}
A_TROTTOIR = {"primary", "secondary", "tertiary", "residential", "unclassified"}
CHEMINS = {"track", "path", "bridleway"}
ANNEXES = {"shed", "garage", "garages", "roof", "carport", "hut", "allotment_house", "toilets", "service", "transformer_tower"}

r2 = cv.r2
polygones = cv.polygones
h32 = cv.h32
choix = cv.choix


def carre_de(x, z):
    """Le carré (colonne, rang) qui contient ce point ; au bord, le plus proche."""
    return (min(max(int((x - X0) // COTE), 0), COLONNES - 1), min(max(int((z - Z0) // COTE), 0), RANGS - 1))


def boite_du_carre(i, j):
    return box(X0 + i * COTE, Z0 + j * COTE, X0 + (i + 1) * COTE, Z0 + (j + 1) * COTE)


# --- Lecture ------------------------------------------------------------------------------------

def charger(dossier):
    """Les données brutes, en mètres, avec un index par couche."""
    cache = os.path.join(dossier, "local.pkl")
    if os.path.exists(cache):
        with open(cache, "rb") as f:
            return completer_les_rails(pickle.load(f))
    zone = REGION.buffer(LOIN * COTE)
    brut = {}
    for nom in ("buildings", "parts", "segments", "infra", "land", "land_use", "water"):
        liste = []
        for o in cv.lire(dossier, nom):
            g = cv.vers_local(swkt.loads(o.pop("wkt")))
            if "Polygon" in g.geom_type:
                g = g.buffer(0)
            if not g.is_empty and g.intersects(zone):
                o["g"] = g
                o["nom"] = cv.nom_de(o)
                liste.append(o)
        brut[nom] = liste
    with open(cache, "wb") as f:
        pickle.dump(brut, f)
    return completer_les_rails(brut)


# Rue de Létanduère, le tram roule au milieu des voitures : la carte n'y connaît que la rue.
RAILS_DANS_LA_RUE = [((182.1, 1738.3), (132.5, 1347.1)), ((179.2, 1744.0), (56.0, 764.0)), ((56.0, 742.0), (46.9, 695.6))]


def completer_les_rails(brut):
    """Ajoute aux données les rails des rues que tram et voitures se partagent."""
    voisins = {}
    for o in brut["segments"]:
        if o["subtype"] == "road" and o.get("class") in RUES | {"service"} and o["g"].intersects(box(20, 700, 260, 1800)):
            pts = [(round(x, 2), round(z, 2)) for x, z in o["g"].coords]
            for a, b in zip(pts, pts[1:]):
                if a != b:
                    voisins.setdefault(a, {})[b] = voisins.setdefault(b, {})[a] = math.dist(a, b)
    bouts = [c for o in brut["segments"] if o["subtype"] == "rail" and o.get("class") == "tram" for c in (o["g"].coords[0], o["g"].coords[-1])]
    for trou in RAILS_DANS_LA_RUE:
        # Les deux bouts rejoignent exactement les rails connus.
        depart, arrivee = (min(bouts, key=lambda q: math.dist(q, p)) for p in trou)
        a, b = (min(voisins, key=lambda q: math.dist(q, p)) for p in (depart, arrivee))
        tas, vus = [(0.0, a, None)], {}
        while tas and b not in vus:
            d, p, avant = heapq.heappop(tas)
            if p in vus:
                continue
            vus[p] = avant
            for q, l in voisins[p].items():
                if q not in vus:
                    heapq.heappush(tas, (d + l, q, p))
        trace = [b] if b in vus else []
        while trace and vus.get(trace[-1]) is not None:
            trace.append(vus[trace[-1]])
        if len(trace) < 2 or LineString(trace).length > 1.3 * math.dist(depart, arrivee):
            trace = []                                   # aucune rue ne suit la voie : tout droit
        brut["segments"].append({"id": "rails-%d" % len(brut["segments"]), "subtype": "rail", "class": "tram", "nom": "", "connectors": [],
                                 "g": LineString([arrivee] + trace + [depart]).simplify(0.05)})
    return brut


class Couche:
    """Une couche des données brutes, qu'on interroge par zone."""

    def __init__(self, liste):
        self.liste = liste
        self.index = STRtree([o["g"] for o in liste])

    def dans(self, zone):
        return [self.liste[k] for k in sorted(self.index.query(zone, predicate="intersects"))]


def aire_des(liste):
    return sum(g.area for g in liste)


def bout_a_bout(lignes):
    """Les lignes, soudées là où elles se touchent."""
    u = unary_union([l for l in lignes if not l.is_empty] or [LineString()])
    if u.geom_type == "MultiLineString":
        u = linemerge(u)
    return [g for g in getattr(u, "geoms", [u]) if g.geom_type == "LineString" and not g.is_empty]


# --- Îlots : ce qu'il y a entre les rues ----------------------------------------------------------

def ilots(brut):
    """Chaque îlot entre les rues, avec sa sorte : « ville » (cours pavées), « jardin » ou « campagne »."""
    zone = REGION.buffer(MARGE + 10)
    axes = [o["g"] for o in brut["segments"] if o["subtype"] == "road" and o.get("class") in RUES and o["g"].intersects(zone)]
    faces = [f for f in polygonize(unary_union(axes + [zone.exterior])) if zone.contains(f.representative_point())]
    bats = [o["g"] for o in brut["buildings"]]
    index = STRtree([g.centroid for g in bats])
    res = []
    for f in faces:
        dedans = [bats[k] for k in index.query(f, predicate="contains")]
        couvert = aire_des(dedans) / f.area
        au_bord = f.distance(CENTRE) < 1.0
        if couvert > (0.24 if au_bord else 0.40):
            sorte = "ville"
        elif couvert > 0.045 or (len(dedans) >= 4 and f.area < 40000):
            sorte = "jardin"
        else:
            sorte = "campagne"
        res.append({"g": f, "sorte": sorte, "couvert": couvert, "maisons": len(dedans)})
    return res


# --- Toits ----------------------------------------------------------------------------------------

def nettoyer(points):
    """Retire les points inutiles : trop proches, ou alignés avec leurs voisins."""
    encore = True
    while encore and len(points) > 3:
        encore = False
        for k in range(len(points)):
            a, b, c = points[k - 1], points[k], points[(k + 1) % len(points)]
            ab, bc = math.dist(a, b), math.dist(b, c)
            croix = abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]))
            if ab < 0.35 or croix < 0.05 * max(ab * bc, 0.01):
                points.pop(k)
                encore = True
                break
    return points


def toiture(poly, y0, pente, graine, pignons, haut_max=5.2):
    """Toit à pans exacts (squelette droit) : [y0, nombre de coins, [x, z, hauteur...], triangles, triangles de pignon].

    Avec des pignons, les bouts triangulaires des ailes sont redressés en murs."""
    if poly.interiors:
        return None
    large = poly.simplify(0.3).buffer(0.22, join_style="mitre", mitre_limit=2.0)
    if large.geom_type != "Polygon":
        return None
    pts = nettoyer([tuple(p) for p in orient(large, 1.0).exterior.coords[:-1]])
    if not 3 <= len(pts) <= 36 or not Polygon(pts).is_valid:
        return None
    try:
        pos, ids, aretes, _ = squelette.interior_straight_skeleton([(x, z, 0.0) for x, z in pts], as_graph=False)
    except Exception:
        return None
    noeuds = {int(i): (float(p[0]), float(p[1])) for i, p in zip(ids, pos)}
    voisins = {i: [] for i in noeuds}
    for a, b in aretes:
        voisins[int(a)].append(int(b))
        voisins[int(b)].append(int(a))
    for i, liste in voisins.items():
        liste.sort(key=lambda j: math.atan2(noeuds[j][1] - noeuds[i][1], noeuds[j][0] - noeuds[i][0]))
    coins = []
    for p in pts:
        i = min(noeuds, key=lambda n: math.dist(noeuds[n], p))
        if math.dist(noeuds[i], p) > 0.01 or i in coins:
            return None
        coins.append(i)
    n = len(coins)
    haut, faces = {i: 0.0 for i in coins}, []
    for k in range(n):
        a, b = coins[k], coins[(k + 1) % n]
        face, u, v = [a], a, b
        while v != a and len(face) < 60:
            face.append(v)
            liste = voisins[v]
            u, v = v, liste[liste.index(u) - 1]             # tourner au plus serré, l'intérieur à gauche
        if v != a or len(face) < 3:
            return None
        (ax, az), (bx, bz) = noeuds[a], noeuds[b]
        l = math.dist((ax, az), (bx, bz))
        for i in face[2:]:
            h = abs((bx - ax) * (noeuds[i][1] - az) - (bz - az) * (noeuds[i][0] - ax)) / l
            haut[i] = max(haut.get(i, 0.0), h) if i not in haut else min(haut[i], h)
        faces.append(face)
    sommet = max(haut.values())
    if sommet < 0.3:
        return None
    pente = min(pente, haut_max / sommet)
    droits = set()
    if pignons:
        for k, face in enumerate(faces):
            s = face[-1]
            l = math.dist(noeuds[face[0]], noeuds[face[1]])
            if len(face) == 3 and len(voisins[s]) == 3 and 3.0 < l < 12.5 and not any(s in faces[q] for q in droits):
                (ax, az), (bx, bz) = noeuds[face[0]], noeuds[face[1]]
                noeuds[s] = ((ax + bx) / 2, (az + bz) / 2)
                droits.add(k)
    ordre = coins + [i for i in noeuds if i not in coins and i in haut]
    rang = {i: r for r, i in enumerate(ordre)}
    toit, murs = [], []
    for k, face in enumerate(faces):
        if k in droits:
            murs += [rang[i] for i in face]
            continue
        verts = np.array([noeuds[i] for i in face], dtype=np.float64)
        if abs(Polygon(verts).area) < 0.02:
            continue
        toit += [rang[face[int(t)]] for t in earcut.triangulate_float64(verts, np.array([len(face)], dtype=np.uint32))]
    if not toit:
        return None
    sommets = [v for i in ordre for v in (r2(noeuds[i][0]), r2(noeuds[i][1]), r2(haut[i] * pente))]
    return [r2(y0), n, sommets, toit, murs, graine % 500], sommet * pente


# --- Un bloc de quelques carrés --------------------------------------------------------------------

class Bloc:
    def __init__(self, bi, bj):
        self.carres = [(i, j) for i in range(bi * BLOC, min((bi + 1) * BLOC, COLONNES)) for j in range(bj * BLOC, min((bj + 1) * BLOC, RANGS))]
        self.zone = unary_union([boite_du_carre(*c) for c in self.carres])
        self.large = self.zone.buffer(MARGE, join_style="mitre")
        self.alea = random.Random(bi * 1009 + bj * 9176)
        self.s = cv.Sortie()
        self.toitures = []
        self.loin = []
        self.chez = {}                                    # les pièces d'un bâtiment, et le carré où il habite

    # -- Outils
    def a_moi(self, x, z):
        return carre_de(x, z) in self.carres and (REGION.contains(Point(x, z)) or not CENTRE.contains(Point(x, z)))

    def sol(self, geom, couleur, y, style=0, type_="s", simplifier=0.3):
        """Un sol, coupé au bord des carrés : chacun se dessine seul."""
        if geom is None or geom.is_empty:
            return
        if simplifier:
            geom = geom.simplify(simplifier, preserve_topology=True).buffer(0)
        for c in self.carres:
            morceau = geom.intersection(boite_du_carre(*c))
            if not morceau.is_empty:
                self.s.prisme(type_, couleur, y if type_ != "x" else -1, y, morceau, simplifier=0, style=style)

    # -- Eau, rues, rails
    def lire_les_eaux(self):
        eaux, sables, bassins, ruisseaux = [], [], [], []
        for w in D["water"].dans(self.large):
            g = w["g"].intersection(self.large)
            if w["class"] == "shoal":
                sables.append(g)
            elif "Polygon" not in w["g"].geom_type:
                if w["class"] in ("stream", "ditch", "canal") and w["g"].length < 4000:
                    ruisseaux.append(g.buffer(1.1 if w["class"] != "canal" else 2.0))
            elif w["class"] == "swimming_pool" or (w["g"].area < 160 and w["subtype"] == "human_made"):
                bassins.append(w["g"])
            else:
                eaux.append(g)
        self.sable = unary_union(sables)
        self.eau = unary_union(eaux).buffer(0).difference(self.sable)
        self.ruisseau = unary_union(ruisseaux).difference(self.eau.buffer(0.2)) if ruisseaux else Polygon()
        self.piscines = bassins

    def lire_les_rues(self):
        self.rues, ponts = [], []                      # rues : (ligne, largeur, classe)
        self.trams, self.rails, tunnels = [], [], []
        for o in D["infra"].dans(self.large):
            if o["subtype"] == "bridge" and "Polygon" in o["g"].geom_type:
                ponts.append(o["g"].intersection(self.large))
        for r in D["segments"].dans(self.large):
            ligne = r["g"]
            if ligne.geom_type != "LineString":
                continue
            cls = r.get("class") or "unknown"
            if r["subtype"] == "rail":
                if cls not in ("tram", "standard_gauge"):
                    continue
                largeur = 1.6 if cls == "tram" else 3.4
            else:
                largeur = cv.LARGEURS.get(cls, 4)
                for w in r.get("width_rules") or []:
                    if w.get("value") and not w.get("between"):
                        largeur = max(1.5, min(float(w["value"]), 20))
            pieces = [ligne]
            for d in r.get("road_flags") or r.get("rail_flags") or []:
                a, b = d.get("between") or [0.0, 1.0]
                valeurs = d.get("values", [])
                if "is_bridge" in valeurs:
                    ponts.append(substring(ligne, a * ligne.length, b * ligne.length).buffer(largeur / 2 + 0.6, cap_style="flat"))
                if ("is_tunnel" in valeurs or "is_underground" in valeurs) and cls not in ("footway", "cycleway", "path"):
                    cache = substring(ligne, a * ligne.length, b * ligne.length).buffer(0.05)
                    tunnels.append(cache)
                    pieces = [g for p in pieces for g in getattr(p.difference(cache), "geoms", [p.difference(cache)]) if g.length > 0.1]
            for p in pieces:
                p = p.intersection(self.large)
                for q in getattr(p, "geoms", [p]):
                    if q.geom_type != "LineString" or q.length < 0.05:
                        continue
                    if r["subtype"] == "rail":
                        (self.trams if cls == "tram" else self.rails).append(q)
                    else:
                        self.rues.append((q, largeur, cls))

        def bandes(garder, rond=3):
            return unary_union([l.buffer(w / 2, quad_segs=rond) for l, w, c in self.rues if garder(c)] or [Polygon()])

        self.chaussee = bandes(lambda c: c not in cv.PIETONS and c not in CHEMINS)
        self.a_pied = bandes(lambda c: c in cv.PIETONS and c not in CHEMINS)
        self.chemins = bandes(lambda c: c in CHEMINS)
        self.ponts = unary_union([p.buffer(0) for p in ponts if not p.is_empty]) if ponts else Polygon()
        self.mouille = self.eau.difference(self.ponts)

    def poser_les_rues(self):
        s = self.s
        villes = unary_union([o["g"] for o in D["ilots"].dans(self.large) if o["sorte"] != "campagne"] or [Polygon()]).buffer(4)
        bordees = unary_union([l.buffer(w / 2) for l, w, c in self.rues if c in A_TROTTOIR] or [Polygon()])
        gene = unary_union([self.occupe.buffer(0.05), self.eau.difference(self.ponts)])
        self.trottoir = bordees.buffer(2.4, quad_segs=2).difference(self.chaussee).difference(gene).intersection(villes)
        self.sol(self.chemins.difference(self.chaussee), TERRE, cv.Y_ROUTE - 0.02)
        self.sol(self.chaussee, 0x707688, cv.Y_ROUTE, cv.STYLE_ROUTE)
        self.sol(self.a_pied, 0xD9CDB8, cv.Y_PIETON, cv.STYLE_PAVES)
        self.sol(self.trottoir, 0xCBC6BC, cv.Y_ROUTE + 0.015, cv.STYLE_PAVES, simplifier=0.25)
        self.sol(self.trottoir.intersection(self.chaussee.buffer(0.22, quad_segs=2)), 0xF0ECE2, cv.Y_ROUTE + 0.025, simplifier=0.08)
        # Marquages : pointillés au milieu des grandes rues, bandes de rive de l'autoroute.
        tirets = []
        for ligne, largeur, cls in self.rues:
            if largeur < 8 or cls not in RUES:
                continue
            d = 0.0
            while d + 3.0 < ligne.length:
                tirets.append(substring(ligne, d, d + 3.0).buffer(0.08, cap_style="flat"))
                d += 9.0
            if cls in ("motorway", "trunk"):
                for cote in (1, -1):
                    tirets.append(ligne.offset_curve(cote * (largeur / 2 - 0.6)).buffer(0.09, cap_style="flat"))
        for o in D["infra"].dans(self.zone):
            if o["class"] == "crossing" and o["g"].geom_type == "Point":
                tirets += self.passage_pieton(o["g"])
        if tirets:
            self.sol(unary_union(tirets), 0xF4F1E8, cv.Y_ROUTE + 0.018, simplifier=0.02)
        # Tram et chemin de fer.
        if self.trams:
            self.sol(unary_union([l.buffer(1.25) for l in self.trams]), 0x8A8F9C, cv.Y_TRAM)
            files = [v.offset_curve(e).buffer(0.05, cap_style="flat") for v in bout_a_bout(self.trams) if v.length > 6 for e in (0.72, -0.72)]
            self.sol(unary_union(files or [Polygon()]), 0x4E5464, cv.Y_TRAM + 0.012, simplifier=0.03)
        if self.rails:
            voies = [v for v in bout_a_bout(self.rails) if v.length > 6]
            ballast = unary_union([v.buffer(2.1, cap_style="flat") for v in voies] or [Polygon()]).buffer(0.9).buffer(-0.9)
            self.voie_ferree = ballast
            self.sol(ballast.difference(self.chaussee), GRAVIER, cv.Y_ROUTE - 0.03)
            files = [v.offset_curve(e).buffer(0.07, cap_style="flat") for v in voies for e in (0.72, -0.72)]
            self.sol(unary_union(files or [Polygon()]), 0x7E7A80, cv.Y_ROUTE + 0.05, simplifier=0.05)
        # Ponts : le tablier passe juste sous la chaussée, les parapets longent l'eau.
        tablier = self.ponts.intersection(self.eau.buffer(4))
        if not tablier.is_empty:
            self.sol(tablier, 0xD8CCB4, cv.Y_PONT, simplifier=0.2)
            for p in polygones(tablier):
                bord = p.exterior.intersection(self.eau.buffer(-0.8))
                for seg in getattr(bord, "geoms", [bord]):
                    if seg.length > 1:
                        for bout in self.couper(seg, 60):
                            s.prisme("b", 0xE9DFCB, 0.0, 1.05, bout.buffer(0.25, cap_style="flat"), simplifier=0.1)

    def passage_pieton(self, p):
        """Bandes blanches en travers de la rue la plus proche."""
        k = self.index_rues.query_nearest(p, max_distance=2.0)
        if len(k) == 0:
            return []
        ligne, largeur, cls = self.rues[k[0]]
        if largeur < 5 or cls not in RUES:
            return []
        ca, sa = self.direction(ligne, p)
        res = []
        for n in range(int(largeur)):
            t = -largeur / 2 + 0.5 + n
            cx, cz = p.x - sa * t, p.y + ca * t
            res.append(Polygon([(cx + ca * u - sa * v, cz + sa * u + ca * v) for u, v in ((1.3, 0.25), (-1.3, 0.25), (-1.3, -0.25), (1.3, -0.25))]))
        return res

    @staticmethod
    def direction(ligne, p):
        d = ligne.project(p)
        a, b = ligne.interpolate(max(d - 1, 0)), ligne.interpolate(min(d + 1, ligne.length))
        n = math.dist((a.x, a.y), (b.x, b.y)) or 1.0
        return (b.x - a.x) / n, (b.y - a.y) / n

    @staticmethod
    def couper(ligne, pas):
        n = max(1, round(ligne.length / pas))
        return [substring(ligne, k * ligne.length / n, (k + 1) * ligne.length / n) for k in range(n)] if ligne.geom_type == "LineString" else []

    # -- Sols
    def poser_les_sols(self):
        """Un vrai puzzle : aucun grand sol n'en recouvre un autre, sinon ils scintilleraient au loin."""
        pris = [self.eau]
        deja = self.eau
        self.sol(self.eau, EAU, cv.Y_EAU, type_="e")
        self.par_sorte = {}

        def etendre(geoms, couleur, style, y, nom=None):
            nonlocal deja
            u = unary_union([g for g in geoms if not g.is_empty]).intersection(self.large).buffer(0)
            reste = u.difference(deja).buffer(-0.02).buffer(0.02) if not u.is_empty else u
            if reste.is_empty:
                return
            self.sol(reste, couleur, y, style)
            if nom:
                self.par_sorte[nom] = unary_union([self.par_sorte.get(nom, Polygon()), reste])
            pris.append(u)
            deja = unary_union([deja, u])

        if not self.sable.is_empty:
            etendre([self.sable], SABLE, 0, 0.06, "sable")
        self.terrains()
        for couche, classes, couleur, style in COUVERTS:
            groupes = {}
            for o in D[couche].dans(self.large):
                if o.get("class") in classes and "Polygon" in o["g"].geom_type:
                    teinte = couleur if isinstance(couleur, int) else choix(couleur, h32(o["id"]))
                    groupes.setdefault(teinte, []).append(o["g"])
            nom = sorted(classes)[0]
            for teinte, geoms in sorted(groupes.items()):
                etendre(geoms, teinte, style, 0.04, nom)
        self.jardins = []
        for sorte, couleur, style in (("ville", VILLE, cv.STYLE_PAVES), ("jardin", JARDIN, 0), ("campagne", CAMPAGNE, 0)):
            geoms = [o["g"] for o in D["ilots"].dans(self.large) if o["sorte"] == sorte]
            avant = deja
            etendre(geoms, couleur, style, 0.02, sorte)
            if sorte == "jardin" and geoms:
                self.jardins = polygones(unary_union(geoms).difference(avant))
        # Ce que les rues recouvrent, et le fond qu'on aperçoit entre deux morceaux du puzzle.
        self.sol(self.large.difference(deja), JARDIN, 0.02)
        self.sol(self.large.difference(self.eau.buffer(-1.0)), JARDIN, -0.12, simplifier=1.0)
        self.sol(self.ruisseau, EAU, 0.07, type_="e", simplifier=0.2)
        for p in self.piscines:
            c = p.centroid
            if self.a_moi(c.x, c.y) and p.area > 6:
                self.s.prisme("s", 0xF1ECE0, 0.06, 0.06, p.buffer(0.9, join_style="mitre").difference(p), simplifier=0.1)
                self.s.prisme("e", EAU, 0.07, 0.07, p, simplifier=0.1)
                self.s.prisme("x", 0, -1, 1.6, p.buffer(-0.1), simplifier=0.2)

    def terrains(self):
        """Terrains de sport : le revêtement et les lignes blanches dépendent de la taille."""
        for o in D["land_use"].dans(self.zone):
            if o["class"] not in ("pitch", "track") or "Polygon" not in o["g"].geom_type:
                continue
            g = o["g"]
            c = g.centroid
            if not self.a_moi(c.x, c.y) or g.intersects(self.eau):
                continue
            rect = g.minimum_rotated_rectangle
            coins = list(rect.exterior.coords)[:4]
            if math.dist(coins[0], coins[1]) < math.dist(coins[1], coins[2]):
                coins = coins[1:] + coins[:1]
            long, large = math.dist(coins[0], coins[1]), math.dist(coins[1], coins[2])
            grand = long > 60 and large > 38 and g.area > 0.85 * rect.area
            tennis = 21 < long < 40 and 9 < large < 21 and g.area > 0.85 * rect.area
            couleur = 0x79C257 if grand else (choix([0xC96F52, 0x4F9A78, 0x4F86B8], h32(o["id"])) if tennis else choix([0xB9C7A0, 0xC98663, 0x8E97A6], h32(o["id"])))
            self.s.prisme("s", couleur, 0.055, 0.055, g, simplifier=0.2)
            if not (grand or tennis):
                continue
            ux, uz = (coins[1][0] - coins[0][0]) / long, (coins[1][1] - coins[0][1]) / long
            vx, vz = (coins[2][0] - coins[1][0]) / large, (coins[2][1] - coins[1][1]) / large
            m = c if not grand else rect.centroid

            def point(a, b):
                return (m.x + ux * a + vx * b, m.y + uz * a + vz * b)

            def cadre(a0, b0, a1, b1):
                return LineString([point(a0, b0), point(a1, b0), point(a1, b1), point(a0, b1), point(a0, b0)])

            if grand:
                a, b = long / 2 - 2.5, large / 2 - 2.5
                traits = [cadre(-a, -b, a, b), LineString([point(0, -b), point(0, b)]), Point(point(0, 0)).buffer(9.15).exterior]
                traits += [cadre(k * a, -min(20, b), k * (a - 16.5), min(20, b)) for k in (1, -1)]
            else:
                a, b = 11.88, 5.48
                traits = [cadre(-a, -b, a, b), cadre(-a, -4.11, a, 4.11), cadre(-6.4, -4.11, 6.4, 4.11), LineString([point(-6.4, 0), point(6.4, 0)])]
            self.s.prisme("s", 0xF7F5EE, 0.07, 0.07, unary_union([t.buffer(0.06 if not tennis else 0.04, cap_style="flat") for t in traits]), simplifier=0.03)
            if tennis:
                self.s.prisme("b", 0x59606E, 0.0, 1.0, LineString([point(0, -6.2), point(0, 6.2)]).buffer(0.05, cap_style="flat"), simplifier=0)

    # -- Bâtiments
    def lire_les_batiments(self):
        """Écarte les doublons des différentes sources et rogne ceux qui se chevauchent."""
        def priorite(b):
            return 0 if "OpenStreetMap" in ((b.get("sources") or [{}])[0].get("dataset") or "") else 1

        liste = []
        for b in sorted(D["buildings"].dans(self.large), key=priorite):
            if b.get("is_underground") or b["g"].area < 9 or (b.get("class") == "shelter" and b["g"].area < 25):
                continue
            liste.append((b, b["g"]))
        index = STRtree([g for _, g in liste])
        retenus = {}
        for no, (b, g) in enumerate(liste):
            gene = [retenus[k] for k in index.query(g, predicate="intersects") if k in retenus]
            if gene:
                deja = unary_union(gene)
                commun = g.intersection(deja).area
                if commun > 0.5 * g.area:
                    continue
                if commun > 0.5:
                    g = g.difference(deja.buffer(0.05)).buffer(0)
            g = max(polygones(g), key=lambda q: q.area, default=None)
            if g is not None and g.area >= 9:
                retenus[no] = g
        self.batiments = [(liste[no][0], g) for no, g in retenus.items()]
        self.emprises = [g for _, g in self.batiments]
        self.index_bat = STRtree(self.emprises or [Point(1e9, 1e9)])
        self.occupe = unary_union(self.emprises) if self.emprises else Polygon()
        if monuments.ROCHE.intersects(self.large):
            self.occupe = unary_union([self.occupe, monuments.ROCHE])

    def cote_de(self, a, b, propre):
        """0 : sur la rue, 1 : contre un voisin, 2 : côté cour."""
        dx, dz = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dz)
        if l < 0.5:
            return 1
        nx, nz = dz / l, -dx / l
        contre = 0
        for t in (0.25, 0.5, 0.75):
            q = Point(a[0] + dx * t + nx * 1.0, a[1] + dz * t + nz * 1.0)
            contre += any(k != propre for k in self.index_bat.query(q, predicate="intersects"))
        if contre >= 2:
            return 1
        q = Point(a[0] + dx * 0.5 + nx * 2.0, a[1] + dz * 0.5 + nz * 2.0)
        return 0 if len(self.index_rues.query(q, predicate="dwithin", distance=20.0)) else 2

    def murs(self, no, poly, couleur, y0, y1, style, famille, sans_dessus=False):
        avant = len(self.s.prismes)
        self.s.prisme("b", couleur, y0, y1, poly, style=style, famille=famille)
        for p in self.s.prismes[avant:]:
            if style & cv.STYLE_FENETRES:
                cotes = []
                for anneau in p[4]:
                    pts = list(zip(anneau[0::2], anneau[1::2]))
                    cotes += [self.cote_de(pts[k], pts[(k + 1) % len(pts)], no) for k in range(len(pts))]
                p.append(cotes)
            if sans_dessus:
                p[5] = []

    def silhouette(self, poly, h, toit, mur, couleur_toit):
        rect = poly.minimum_rotated_rectangle
        if rect.geom_type != "Polygon":
            return
        c = list(rect.exterior.coords)[:4]
        a, b = math.dist(c[0], c[1]), math.dist(c[1], c[2])
        u = (c[0], c[1]) if a >= b else (c[1], c[2])
        angle = math.atan2(u[1][1] - u[0][1], u[1][0] - u[0][0]) % math.pi
        # Une forme en L ou en T remplit mal son rectangle : on la réduit pour ne pas alourdir l'horizon.
        k = math.sqrt(min(1.0, poly.area / max(rect.area, 1.0)))
        m = rect.centroid
        self.loin.append((m.x, m.y, max(a, b) / 2, min(a, b) / 2 * k, angle, h, toit, mur, couleur_toit))

    def poser_les_batiments(self):
        self.maisons = []                                 # (polygone, graine) : ce qui a un jardin et une clôture
        s = self.s
        tas = (s.prismes, s.toits, self.toitures, s.fleches, s.cheminees)
        for no, (b, poly) in enumerate(self.batiments):
            c = poly.centroid
            carre = carre_de(c.x, c.y)
            if carre not in self.carres or not poly.intersects(REGION):
                continue
            avant = [len(t) for t in tas]
            self.batiment(no, b, poly)
            # À cheval sur deux carrés, un bâtiment reste entier : ses murs et son toit vont dans le même.
            for t, n in zip(tas, avant):
                self.chez.update((id(piece), carre) for piece in t[n:])

    def batiment(self, no, b, poly):
        s, graine, aire, cls, nom = self.s, h32(b["id"]), poly.area, b.get("class") or "", b["nom"]
        tirage = (graine >> 7) % 100
        haut = float(b["height"]) if b.get("height") else 0.0
        etages = float(b["num_floors"]) if b.get("num_floors") else 0.0
        c = poly.centroid
        ardoise = choix(cv.ARDOISE, graine >> 5)
        if cls in ("church", "chapel", "cathedral") or nom.startswith(("Église Saint", "Basilique")):
            self.eglise(poly, haut, graine, nom)
            return
        if nom in monuments.MONUMENTS:
            monuments.MONUMENTS[nom](self, no, poly, graine)
            return
        if cls == "greenhouse":
            h = min(max(haut, 3.2), 5.0)
            s.prisme("b", 0xD3E7E2, 0, h, poly)
            self.silhouette(poly, h, 0.0, 0xD3E7E2, 0xDDEFEA)
            return
        if aire < 34 or cls in ANNEXES:
            # Abris de jardin, garages : un petit toit bas.
            h = min(haut, 3.4) if haut else 2.4 + (graine % 4) * 0.12
            couleur = cv.nuance(choix(cv.CREPIS + [0xB98F68, 0xA87F5C, 0x8D9A8A], graine >> 3), graine)
            s.prisme("b", couleur, 0, h, poly)
            rect = poly.minimum_rotated_rectangle
            if aire < 90 and rect.geom_type == "Polygon" and aire > 0.8 * rect.area:
                s.prismes[-1][5] = []
                cv.toit_a_quatre_pans(s, poly, h, choix(cv.ARDOISE + cv.TUILES, graine >> 9))
                s.toits[-1][2] = min(s.toits[-1][2], 1.1)
            else:
                s.prisme("b", cv.TERRASSE, h, h + 0.12, poly.buffer(-0.15, join_style="mitre"))
            return
        activite = cls in ("commercial", "office", "retail", "parking", "school", "college", "hospital", "industrial", "supermarket",
                           "warehouse", "kindergarten", "sports_centre", "sports_hall", "stadium", "hotel", "university", "service")
        immeuble = cls in ("apartments", "dormitory", "residential") or (etages >= 3 and not activite)
        grand = aire > (420 if immeuble else 330)
        if etages:
            h = etages * 3.0 + 0.8
        elif haut:
            h = haut * (0.8 if haut < 9 and not grand else 1.0)
        elif immeuble:
            h = 10.0 + (graine % 4) * 3.0
        elif activite or grand:
            h = 5.0 + (graine % 5) * 0.7 if aire > 700 else 6.6 + (graine % 3) * 0.5
        else:
            h = 3.8 if tirage < 46 else 6.7 + (graine % 5) * 0.1
        h = max(h, 3.7)
        # Famille de façade : enduits clairs et tuffeau, brique et schiste de temps en temps.
        logement = immeuble or (grand and not activite and h > 9.5)
        if logement and h > 8.5 and (grand or h > 11) and tirage < 86:
            famille = cv.BARRE
        elif activite or (grand and not immeuble):
            famille = cv.MODERNE
        elif tirage < 9:
            famille = cv.BRIQUE
        elif tirage < 18:
            famille = cv.MOELLON
        elif tirage < 62:
            famille = cv.CREPI
        else:
            famille = cv.TUFFEAU_CLASSIQUE
        plat = famille in (cv.MODERNE, cv.BARRE)
        couleur = cv.nuance({cv.MODERNE: choix(cv.MODERNES, graine >> 3), cv.BARRE: choix(BETONS, graine >> 3), cv.BRIQUE: choix(cv.BRIQUES, graine >> 3),
                             cv.MOELLON: choix(cv.MOELLONS, graine >> 3), cv.CREPI: choix(cv.CREPIS, graine >> 3)}.get(famille, choix(cv.TUFFEAU, graine >> 3)), graine)
        style = cv.STYLE_FENETRES
        commerce = cls == "retail" or (len(self.index_grandes.query(poly, predicate="dwithin", distance=7.0)) and (graine % 10) < 4)
        if commerce and not plat:
            style |= cv.STYLE_COMMERCE
        if plat:
            self.murs(no, poly, couleur, 0, h, style, famille)
            s.prisme("b", cv.TERRASSE, h, h + 0.5, poly.buffer(-0.4, join_style="mitre"))
            ed = poly.buffer(-max(2.0, math.sqrt(aire) * 0.3), join_style="mitre")
            if not ed.is_empty and ed.area > 8:
                p0 = ed.representative_point()
                s.prisme("b", choix(cv.ZINC, graine), h + 0.5, h + 2.4, p0.buffer(1.6, cap_style="square"))
            self.silhouette(poly, h, 0.0, couleur, cv.TERRASSE)
            return
        if famille == cv.BRIQUE and graine % 2 or (graine >> 11) % 9 == 0:
            ardoise = choix(cv.TUILES, graine >> 5)
        pente = 0.86 if h > 5 else 0.74
        res = toiture(poly, h, pente, graine, pignons=(graine >> 13) % 10 < 6) if aire < 900 else None
        if res:
            fiche, haut_toit = res
            self.murs(no, poly, couleur, 0, h, style, famille, sans_dessus=True)
            self.toitures.append([ardoise, couleur] + fiche)
            if (graine % 3) and aire > 55:
                p0 = poly.representative_point()
                s.cheminees.append([r2(p0.x), r2(p0.y), r2(h + haut_toit * 0.62), round(((graine >> 12) % 628) / 100, 2)])
            self.silhouette(poly, h, haut_toit, couleur, ardoise)
        else:
            comble = poly.buffer(-0.9, join_style="mitre").simplify(0.2)
            self.murs(no, poly, couleur, 0, max(h - 2.0, 3.2), style, famille)
            if not comble.is_empty and comble.area > aire * 0.25:
                s.prisme("b", ardoise, max(h - 2.0, 3.2), h, comble, style=cv.STYLE_LUCARNES | cv.STYLE_ARDOISE)
            self.silhouette(poly, h, 0.0, couleur, ardoise)
        if not immeuble and aire < 330:
            self.maisons.append((poly, graine))

    def toit_d_eglise(self, poly, y0, graine):
        """Le toit suit la nef, le transept et l'abside ; à défaut, il couvre le rectangle qui les contient."""
        # On efface de plus en plus de contreforts, jusqu'à un contour assez simple.
        res = next(filter(None, (toiture(poly.simplify(t), y0, 0.95, graine, pignons=False, haut_max=8.0) for t in (0.6, 1.0, 1.5))), None)
        if res:
            self.toitures.append([choix(cv.ARDOISE, graine), cv.PIERRE_EGLISE] + res[0])
        else:
            cv.toit_a_quatre_pans(self.s, poly, y0, choix(cv.ARDOISE, graine))

    def eglise(self, poly, haut, graine, nom):
        """Une nef de tuffeau, ses contreforts plus bas et son clocher d'ardoise."""
        s = self.s
        corps = 5.5 if poly.area < 120 else 9.5 if poly.area < 600 else 12.0
        # Ce qui fait moins de 2,6 m de large est un contrefort : il s'arrête sous le toit.
        nef = poly.buffer(-1.3, join_style="mitre").buffer(1.3, join_style="mitre").intersection(poly).simplify(0.5)
        nef = max(polygones(nef), key=lambda q: q.area, default=poly)
        if nef.area < 0.75 * poly.area:
            nef = poly
        s.prisme("b", cv.PIERRE_EGLISE, 0, corps, nef, simplifier=0.1, style=cv.STYLE_EGLISE)
        for p in polygones(poly.difference(nef.buffer(0.02))):
            if p.area > 0.5:
                s.prisme("b", cv.PIERRE_EGLISE, 0, corps * 0.74, p, simplifier=0.1)
        self.toit_d_eglise(nef, corps, graine)
        if poly.area < 120:
            self.silhouette(poly, corps, 3.0, cv.PIERRE_EGLISE, cv.ARDOISE[0])
            return
        fleche = max(haut, 30.0 if poly.area < 600 else 42.0)
        cv.tours_eglise(s, poly, corps, fleche * 0.6, fleche, nom.startswith("Basilique"), graine)
        self.silhouette(poly, corps, 5.0, cv.PIERRE_EGLISE, cv.ARDOISE[0])
        x, z = s.fleches[-1][1], s.fleches[-1][2]
        self.loin.append((x, z, 3.2, 3.2, 0.0, fleche * 0.6, fleche * 0.4, cv.PIERRE_EGLISE, cv.ARDOISE[0]))

    # -- Clôtures, haies, vignes
    def poser_les_clotures(self):
        s = self.s
        existantes = []
        for i in D["infra"].dans(self.large):
            if i["subtype"] != "barrier" or "LineString" not in i["g"].geom_type:
                continue
            cls = i["class"]
            haut = i.get("height")
            fiche = {"city_wall": (1.6, 8.0, cv.SCHISTE), "wall": (0.3, 1.7, 0xE6DCC8), "retaining_wall": (0.5, 1.0, 0xD5CAB4),
                     "fence": (0.1, 1.3, cv.GRIS_GRILLE), "hedge": (0.8, 1.4, cv.VERT_HAIE)}.get(cls)
            if fiche is None:
                continue
            existantes.append(i["g"])
            prof, h, couleur = fiche
            h = min(max(float(haut or h), 0.5), 6.0)
            g = i["g"].intersection(REGION).difference(self.mouille).difference(monuments.ROCHE)
            for l in getattr(g, "geoms", [g]):
                if l.geom_type != "LineString" or l.length < 0.4:
                    continue
                for bout in self.couper(l, 80):
                    m = bout.interpolate(0.5, normalized=True)
                    if self.a_moi(m.x, m.y):
                        s.prisme("b", couleur, 0, h, bout.buffer(prof / 2, cap_style="flat", join_style="mitre"), simplifier=0.08)
        self.barrieres = unary_union(existantes) if existantes else Polygon()
        self.devants(existantes)
        # Vignes : des rangs dans le grand sens de la parcelle.
        for o in D["land_use"].dans(self.zone):
            if o["class"] != "vineyard":
                continue
            c = list(o["g"].minimum_rotated_rectangle.exterior.coords)[:4]
            u = max(((c[0], c[1]), (c[1], c[2])), key=lambda e: math.dist(*e))
            angle = math.degrees(math.atan2(u[1][1] - u[0][1], u[1][0] - u[0][0]))
            droit = rotate(o["g"], -angle, origin=(0, 0))
            x0, z0, x1, z1 = droit.bounds
            z = z0 + 1.5
            while z < z1:
                rang = rotate(LineString([(x0, z), (x1, z)]), angle, origin=(0, 0)).intersection(o["g"].buffer(-1.5)).difference(self.chaussee.buffer(2.0)).difference(monuments.ROCHE.buffer(1.5))
                for l in getattr(rang, "geoms", [rang]):
                    if l.geom_type == "LineString" and l.length > 5:
                        for bout in self.couper(l, 45):
                            m = bout.interpolate(0.5, normalized=True)
                            if self.a_moi(m.x, m.y):
                                s.prisme("b", choix([0x6FA23F, 0x7DB04A, 0x659638], int(z)), 0, 1.25, bout.buffer(0.28, cap_style="flat"), simplifier=0)
                z += 3.0

    def devants(self, existantes):
        """Devant chaque maison, au bord du trottoir : un muret, une haie ou une grille, et l'allée qui y mène."""
        s = self.s
        self.allees = []
        if not self.maisons:
            return
        passages = [l.buffer(w / 2 + 0.7) for l, w, c in self.rues if c not in A_TROTTOIR]
        interdits = unary_union(passages + [self.occupe.buffer(0.7), self.eau.buffer(1.0)] + [g.buffer(1.6) for g in existantes])
        bord = unary_union([l.buffer(w / 2) for l, w, c in self.rues if c in A_TROTTOIR] or [Polygon()]).buffer(2.62, quad_segs=2)
        if self.trams:
            interdits = interdits.union(unary_union([l.buffer(2.5) for l in self.trams]))
        lignes = [l for p in polygones(bord.intersection(self.large)) for l in [p.exterior] + list(p.interiors)]
        index = STRtree([m[0] for m in self.maisons])
        zone = prep(self.zone)
        libre = prep(interdits)
        jardin = prep(unary_union(self.jardins).buffer(1.0)) if self.jardins else None
        if jardin is None:
            return
        for ligne in lignes:
            n = int(ligne.length)
            if n < 4:
                continue
            points = [ligne.interpolate(k) for k in range(n)]
            proches = []
            for p in points:
                k = index.query_nearest(p, max_distance=26.0) if zone.contains(p) and jardin.contains(p) and not libre.contains(p) else []
                proches.append(int(k[0]) if len(k) else -1)
            debut = 0
            for k in range(1, n + 1):
                if k < n and proches[k] == proches[debut]:
                    continue
                if proches[debut] >= 0 and k - debut >= 4:
                    self.cloture(points[debut:k], self.maisons[proches[debut]])
                debut = k

    def cloture(self, points, maison):
        s = self.s
        poly, graine = maison
        sorte = (graine >> 15) % 10
        # Le portail : en face de la maison, avec son allée.
        c = poly.centroid
        k = min(range(len(points)), key=lambda q: points[q].distance(c))
        k = min(max(k + (graine >> 4) % 5 - 2, 1), len(points) - 2)
        porte = points[k]
        cible = poly.exterior.interpolate(poly.exterior.project(porte))
        l = porte.distance(cible)
        if 1.0 < l < 24:
            allee = LineString([porte, cible]).buffer(1.35, cap_style="flat")
            if allee.intersection(self.occupe).area < 1.5:
                self.allees.append(allee)
                s.prisme("s", choix([0xD8CCB2, 0xCFC6B6, 0xC9B79C], graine >> 2), 0.05, 0.05, allee, simplifier=0)
                if l > 9.5 and graine % 5 == 0:
                    ux, uz = (cible.x - porte.x) / l, (cible.y - porte.y) / l
                    if self.a_moi(porte.x, porte.y):
                        s.objet("voiture_garee", porte.x + ux * 3.6, porte.y + uz * 3.6, math.atan2(uz, ux))
        if sorte >= 8:
            return                                       # pelouse ouverte sur la rue
        for bout in (points[:max(k - 1, 0)], points[k + 2:]):
            if len(bout) < 3:
                continue
            l = LineString(bout).simplify(0.12)
            m = l.interpolate(0.5, normalized=True)
            if not self.a_moi(m.x, m.y):
                continue
            if sorte < 4:                                # muret, parfois doublé d'une haie
                couleur = cv.nuance(choix([0xF0E8D6, 0xE6DCC8, 0xEAD9C6, 0xD9D2C6], graine >> 6), graine)
                s.prisme("b", couleur, 0, 0.75 + (graine >> 8) % 3 * 0.15, l.buffer(0.12, cap_style="flat", join_style="mitre"), simplifier=0)
                if sorte < 2:
                    s.prisme("b", choix([0x5E9E45, 0x6DAA4C, 0x4F8F3E], graine >> 9), 0, 1.5, self.decaler(l, poly, 0.55).buffer(0.36, cap_style="flat", join_style="mitre"), simplifier=0)
            elif sorte < 7:
                s.prisme("b", choix([0x5E9E45, 0x6DAA4C, 0x4F8F3E, 0x79B255], graine >> 9), 0, 1.15 + (graine >> 8) % 4 * 0.15,
                         self.decaler(l, poly, 0.3).buffer(0.4, cap_style="flat", join_style="mitre"), simplifier=0)
            else:
                s.prisme("b", choix([0xF1EEE6, 0x59606E, 0x7C8A73], graine >> 9), 0, 1.0, l.buffer(0.06, cap_style="flat"), simplifier=0)

    @staticmethod
    def decaler(l, poly, d):
        """La ligne repoussée de d mètres vers la maison."""
        a, b = l.offset_curve(d), l.offset_curve(-d)
        c = poly.centroid
        res = min((g for g in (a, b) if g.geom_type == "LineString" and not g.is_empty), key=lambda g: g.distance(c), default=l)
        return res

    # -- Plantes
    def poser_les_plantes(self):
        s, alea = self.s, self.alea
        gene = [self.occupe.buffer(1.2), self.chaussee.buffer(0.8), self.a_pied.buffer(0.6), self.chemins.buffer(0.7), self.eau.buffer(0.8), self.trottoir.buffer(0.2)]
        gene += [unary_union(self.allees).buffer(0.6)] if self.allees else []
        gene += [self.barrieres.buffer(0.9)] if not self.barrieres.is_empty else []
        gene += [p.buffer(1.5) for p in self.piscines] + [l.buffer(3.0) for l in self.trams + self.rails]
        gene += [o["g"].buffer(0.5) for o in D["land_use"].dans(self.large) if o["class"] in ("pitch", "track", "playground")]
        gene_u = unary_union(gene)
        serre = prep(gene_u)
        poses = {}

        def place(x, z, d):
            """Vrai si aucun arbre n'est à moins de d mètres."""
            ci, cj = int(x // 6), int(z // 6)
            r = int(d // 6) + 1
            for a in range(ci - r, ci + r + 1):
                for b in range(cj - r, cj + r + 1):
                    if any((x - p[0]) ** 2 + (z - p[1]) ** 2 < d * d for p in poses.get((a, b), ())):
                        return False
            poses.setdefault((ci, cj), []).append((x, z))
            return True

        def arbre(x, z, echelle, graine, verifier=True):
            if not self.a_moi(x, z) or not REGION.contains(Point(x, z)) or (verifier and serre.contains(Point(x, z))):
                return False
            s.arbres.append([r2(x), r2(z), round(echelle, 2), graine % 4])
            return True

        # Les vrais arbres d'OpenStreetMap, sauf ceux qui tombent dans un mur ou sur une rue.
        dur = prep(unary_union([self.occupe.buffer(0.6), self.eau, self.chaussee.buffer(0.3)]))
        for l in D["land"].dans(self.zone):
            if l["subtype"] != "tree":
                continue
            g, graine = l["g"], h32(l["id"])
            pts = [g] if g.geom_type == "Point" else [g.interpolate(k / max(1, int(g.length / 8)), normalized=True) for k in range(int(g.length / 8) + 1)]
            for n, p in enumerate(pts):
                if not dur.contains(p) and place(p.x, p.y, 2.0):
                    arbre(p.x, p.y, 0.8 + ((graine + n) % 50) / 100, graine + n, False)

        def semer(geom, aire, ecart, tailles, plante=None):
            """Environ une plante tous les `aire` mètres carrés, à `ecart` mètres au moins l'une de l'autre."""
            for p in polygones(geom.intersection(self.zone)):
                if p.area < aire * 0.5:
                    continue
                x0, z0, x1, z1 = p.bounds
                dedans = prep(p)
                pas = math.sqrt(aire)
                x = x0 + alea.random() * pas
                while x < x1:
                    z = z0 + alea.random() * pas
                    while z < z1:
                        q = (x + alea.uniform(-0.42, 0.42) * pas, z + alea.uniform(-0.42, 0.42) * pas)
                        if dedans.contains(Point(q)) and place(q[0], q[1], ecart):
                            if plante is None:
                                arbre(q[0], q[1], alea.uniform(*tailles), alea.randrange(1000))
                            elif not serre.contains(Point(q)) and self.a_moi(*q):
                                s.vegetation.append([r2(q[0]), r2(q[1]), round(alea.uniform(*tailles), 2), plante(alea)])
                        z += pas
                    x += pas

        semer(self.par_sorte.get("forest", Polygon()), 150, 5.0, (0.95, 1.55))
        semer(self.par_sorte.get("orchard", Polygon()), 42, 4.5, (0.42, 0.6))
        semer(self.par_sorte.get("camp_site", Polygon()), 620, 6.0, (0.7, 1.25))
        for j in self.jardins:
            semer(j, 380, 5.0, (0.42, 0.85))
        semer(self.par_sorte.get("meadow", Polygon()), 6500, 9.0, (0.7, 1.3))
        semer(self.par_sorte.get("campagne", Polygon()), 5000, 9.0, (0.7, 1.3))
        # Le long de l'eau, des arbres et des saules.
        rive = self.eau.buffer(9).difference(self.eau.buffer(2.5)).difference(self.sable.buffer(3))
        semer(rive.difference(self.ponts.buffer(8)), 170, 6.0, (0.7, 1.25))
        # Buissons et fleurs : dans les parcs, les taillis, et au pied des maisons.
        semer(self.par_sorte.get("heath", Polygon()), 34, 1.6, (0.8, 1.5), lambda a: a.randrange(3))
        semer(self.par_sorte.get("camp_site", Polygon()), 260, 2.0, (0.6, 1.4), lambda a: a.randrange(6))
        semer(self.par_sorte.get("flowerbed", Polygon()), 6, 1.0, (0.6, 1.0), lambda a: 3)
        semer(self.par_sorte.get("forest", Polygon()), 420, 2.0, (0.7, 1.3), lambda a: a.randrange(3))
        for poly, graine in self.maisons:
            for k in range(1 + graine % 3):
                p = poly.exterior.interpolate(((graine >> (k + 3)) % 100) / 100, normalized=True)
                c = poly.centroid
                d = math.dist((p.x, p.y), (c.x, c.y)) or 1.0
                x, z = p.x + (p.x - c.x) / d * 1.7, p.y + (p.y - c.y) / d * 1.7
                if not serre.contains(Point(x, z)) and place(x, z, 1.2) and self.a_moi(x, z):
                    s.vegetation.append([r2(x), r2(z), round(0.5 + (graine >> (k + 6)) % 50 / 100, 2), (graine >> k) % 6])

    # -- Mobilier
    TYPES = {
        ("transportation", "street_lamp"): "lampadaire", ("pedestrian", "bench"): "banc", ("waste_management", "waste_basket"): "poubelle",
        ("transit", "bicycle_parking"): "arceau", ("emergency", "fire_hydrant"): "borne_incendie", ("barrier", "bollard"): "potelet",
        ("transportation", "traffic_signals"): "feu", ("transit", "bus_stop"): "abribus", ("power", "catenary_mast"): "poteau_tram",
        ("pedestrian", "artwork"): "statue", ("water", "drinking_water"): "fontaine", ("pedestrian", "post_box"): "boite_lettres",
    }
    RECULS = {"feu": 0.5, "abribus": 1.2, "lampadaire": 0.45, "borne_incendie": 0.6, "poubelle": 0.6, "banc": 0.7, "arceau": 0.6, "boite_lettres": 0.6,
              "statue": 1.6, "fontaine": 0.8, "potelet": 0.15}

    def poser_le_mobilier(self):
        s = self.s
        axes = [(l, w) for l, w, c in self.rues if c in RUES or c in ("service", "unknown")]
        index = STRtree([a[0] for a in axes] or [Point(1e9, 1e9)])
        bati = prep(self.occupe.buffer(0.25))
        lampes = []

        def ranger(p, recul):
            """Écarte un objet de la chaussée : il va sur le trottoir du même côté."""
            for _ in range(3):
                pire = None
                for k in index.query(p, predicate="dwithin", distance=10) if axes else []:
                    l, w = axes[k]
                    manque = w / 2 + recul - l.distance(p)
                    if manque > 0.02 and (pire is None or manque > pire[0]):
                        pire = (manque, l, w)
                if pire is None:
                    return p
                _, l, w = pire
                q = l.interpolate(l.project(p))
                d = p.distance(q)
                if d < 0.05:
                    ca, sa = self.direction(l, p)
                    q, p, d = q, Point(q.x - sa * 0.1, q.y + ca * 0.1), 0.1
                k = (w / 2 + recul) / d
                p = Point(q.x + (p.x - q.x) * k, q.y + (p.y - q.y) * k)
            return None

        for i in D["infra"].dans(self.zone):
            sorte = self.TYPES.get((i["subtype"], i["class"]))
            if sorte is None or i["g"].geom_type != "Point" or not REGION.contains(i["g"]):
                continue
            if sorte == "abribus" and h32(i["id"]) % 10 >= 6:
                continue
            p = ranger(i["g"], self.RECULS.get(sorte, 0.0)) if sorte != "poteau_tram" else i["g"]
            if p is None or bati.contains(p) or not self.a_moi(p.x, p.y):
                continue
            angle = 0.0
            k = self.index_rues.query_nearest(p, max_distance=40.0)
            if len(k):
                ca, sa = self.direction(self.rues[k[0]][0], p)
                angle = math.atan2(sa, ca)
                if sorte in ("abribus", "banc"):
                    q = self.rues[k[0]][0].interpolate(self.rues[k[0]][0].project(p))
                    if -math.sin(angle) * (q.x - p.x) + math.cos(angle) * (q.y - p.y) < 0:
                        angle += math.pi if angle <= 0 else -math.pi
            if sorte == "lampadaire":
                lampes.append(p)
            s.objet(sorte, p.x, p.y, angle)
        self.eclairer(lampes, bati)
        for i in D["infra"].dans(self.zone):
            if (i["subtype"], i["class"]) != ("transit", "parking_space") or i["g"].geom_type != "Polygon":
                continue
            g, c = i["g"], i["g"].centroid
            if not self.a_moi(c.x, c.y) or not REGION.contains(c) or not 8 < g.area < 40 or bati.contains(c) or h32(i["id"]) % 100 < 45:
                continue
            pts = list(g.minimum_rotated_rectangle.exterior.coords)
            a, b = (pts[0], pts[1]) if math.dist(pts[0], pts[1]) >= math.dist(pts[1], pts[2]) else (pts[1], pts[2])
            s.objet("voiture_garee", c.x, c.y, math.atan2(b[1] - a[1], b[0] - a[0]))

    def eclairer(self, lampes, bati):
        """Peu de lampadaires sont relevés hors du centre : on en ajoute tous les 34 m, d'un côté puis de l'autre."""
        tous = list(lampes)
        villes = prep(unary_union([o["g"] for o in D["ilots"].dans(self.large) if o["sorte"] != "campagne"] or [Polygon()]).buffer(3))
        for l, w, c in self.rues:
            if c not in A_TROTTOIR and c != "living_street":
                continue
            n = int(l.length / 34)
            for k in range(n):
                p = l.interpolate((k + 0.5) * l.length / n)
                ca, sa = self.direction(l, p)
                cote = 1 if k % 2 else -1
                x, z = p.x - sa * cote * (w / 2 + 0.5), p.y + ca * cote * (w / 2 + 0.5)
                q = Point(x, z)
                if not self.a_moi(x, z) or not REGION.contains(q) or not villes.contains(q) or bati.contains(q) or self.chaussee.contains(q):
                    continue
                if any(abs(t.x - x) < 24 and abs(t.y - z) < 24 for t in tous):
                    continue
                tous.append(q)
                # Le bras de la lanterne (+x du modèle) s'avance au-dessus de la rue.
                self.s.objet("lampadaire", x, z, math.atan2(-ca * cote, sa * cote))

    # -- Lignes des passants
    def tracer_les_passages(self):
        lignes = [l for l, w, c in self.rues if c in ("footway", "pedestrian", "path", "living_street", "cycleway")]
        villes = unary_union([o["g"] for o in D["ilots"].dans(self.large) if o["sorte"] != "campagne"] or [Polygon()]).buffer(4)
        for l, w, c in self.rues:
            if c in A_TROTTOIR:
                for cote in (1, -1):
                    lignes.append(l.offset_curve(cote * (w / 2 + 1.25)).intersection(villes))
        gene = unary_union([self.occupe.buffer(0.35), self.mouille])
        res = {}
        simples = [g.difference(gene) for l in lignes if not l.is_empty for g in getattr(l, "geoms", [l]) if g.geom_type == "LineString"]
        fusion = MultiLineString(bout_a_bout(simples))
        for c in self.carres:
            coupe = fusion.intersection(boite_du_carre(*c))
            for g in getattr(coupe, "geoms", [coupe]):
                if g.geom_type == "LineString" and g.length > 30:
                    res.setdefault(c, []).append([r2(v) for p in g.simplify(0.35).coords for v in p])
        return res

    # -- Le tout
    def construire(self):
        self.voie_ferree = Polygon()
        self.lire_les_eaux()
        self.lire_les_rues()
        self.index_rues = STRtree([l for l, _, _ in self.rues] or [Point(1e9, 1e9)])
        self.index_grandes = STRtree([l.buffer(w / 2) for l, w, c in self.rues if c in ("primary", "secondary", "tertiary", "pedestrian")] or [Point(1e9, 1e9)])
        self.lire_les_batiments()
        self.poser_les_sols()
        self.poser_les_rues()
        self.poser_les_batiments()
        self.poser_les_clotures()
        self.poser_les_plantes()
        self.poser_le_mobilier()
        facettes = monuments.poser_la_roche(self, D["segments"].dans(monuments.ROCHE))
        passages = self.tracer_les_passages()
        # L'eau arrête les pas, sauf sur les ponts.
        self.sol(self.eau.buffer(-0.3).difference(self.ponts), 0, 3, type_="x")
        res = {c: {"prismes": [], "toits": [], "toitures": [], "fleches": [], "arbres": [], "objets": {}, "cheminees": [], "vegetation": [],
                   "lignes": {"pieton": passages.get(c, [])}} for c in self.carres}

        def ranger(cle, liste, ou):
            for o in liste:
                c = self.chez.get(id(o)) or carre_de(*ou(o))
                if c in res:
                    res[c][cle].append(o)

        ranger("prismes", self.s.prismes, lambda p: (sum(p[4][0][0::2]) / (len(p[4][0]) / 2), sum(p[4][0][1::2]) / (len(p[4][0]) / 2)))
        ranger("toits", self.s.toits, lambda t: (sum(t[3][0::2]) / 4, sum(t[3][1::2]) / 4))
        ranger("toitures", self.toitures, lambda t: (t[4][0], t[4][1]))
        ranger("fleches", self.s.fleches, lambda f: (f[1], f[2]))
        for cle in ("arbres", "vegetation", "cheminees"):
            ranger(cle, getattr(self.s, cle), lambda o: (o[0], o[1]))
        for sorte, liste in self.s.objets.items():
            for o in liste:
                c = carre_de(o[0], o[1])
                if c in res:
                    res[c]["objets"].setdefault(sorte, []).append(o)
        for couleur, t in facettes:
            c = carre_de((t[0] + t[3] + t[6]) / 3, (t[2] + t[5] + t[8]) / 3)
            if c in res:
                res[c].setdefault("facettes", {}).setdefault(couleur, []).extend(t)
        for d in res.values():
            if "facettes" in d:
                d["facettes"] = [[k, v, {monuments.HERBE: 1, monuments.TERRE_CLAIRE: 2}.get(k, 0)] for k, v in d["facettes"].items()]
        return res, self.loin


D = {}


def travailler(bloc):
    try:
        return bloc, Bloc(*bloc).construire()
    except Exception:
        import traceback
        return bloc, traceback.format_exc()


# --- Silhouettes ------------------------------------------------------------------------------------

def silhouettes(bati, brut):
    """Pour chaque carré, et au-delà de la région : [x, z, demi-longueur, demi-largeur, angle, mur, toit, couleurs]."""
    res = {}

    def ajouter(f):
        x, z, a, b, angle, h, toit, mur, couleur = f
        i, j = math.floor((x - X0) / COTE), math.floor((z - Z0) / COTE)
        res.setdefault((i, j), {"b": [], "s": []})["b"].append(
            [round((x - X0 - i * COTE) * 10), round((z - Z0 - j * COTE) * 10), round(a * 10), round(b * 10), round(math.degrees(angle)),
             round(h * 10), round(toit * 10), mur, couleur])

    for f in bati:
        ajouter(f)
    # Hors de la région : rien ne s'y visite, une boîte suffit.
    for b in brut["buildings"]:
        g, c = b["g"], b["g"].centroid
        if g.area < 40 or REGION.contains(c) or CENTRE.buffer(2).contains(c) or b.get("is_underground"):
            continue
        rect = g.minimum_rotated_rectangle
        if rect.geom_type != "Polygon":
            continue
        k, graine = list(rect.exterior.coords)[:4], h32(b["id"])
        a, l = math.dist(k[0], k[1]), math.dist(k[1], k[2])
        u = (k[0], k[1]) if a >= l else (k[1], k[2])
        grand = g.area > 400
        h = float(b.get("height") or 0) or (float(b.get("num_floors") or 0) * 3.0 + 0.8 if b.get("num_floors") else (8.0 + graine % 5 if grand else 4.0 + graine % 3))
        ajouter((c.x, c.y, max(a, l) / 2, min(a, l) / 2, math.atan2(u[1][1] - u[0][1], u[1][0] - u[0][0]) % math.pi, h, 0.0 if grand else 3.0,
                 choix(cv.CREPIS + cv.TUFFEAU, graine >> 3), cv.TERRASSE if grand else choix(cv.ARDOISE, graine >> 5)))
    # Les sols vus de loin : eau, bois, champs, très simplifiés, et la masse des bois.
    eaux = unary_union([w["g"] for w in brut["water"] if "Polygon" in w["g"].geom_type and w["class"] != "shoal" and w["g"].area > 600]).simplify(4)
    sable = unary_union([w["g"] for w in brut["water"] if w["class"] == "shoal"]).simplify(4)
    couches = [(sable, SABLE, 0), (eaux.difference(sable), EAU, 0)] + monuments.roche_au_loin()
    deja = unary_union([eaux, sable, monuments.ROCHE])
    bois = unary_union([o["g"] for o in brut["land"] if o["class"] in ("wood", "forest") and o["g"].area > 900]).buffer(4).buffer(-4).difference(deja).simplify(5)
    couches.append((bois, BOIS, 9))
    deja = unary_union([deja, bois])
    for teintes, classes in ((CHAMPS, ("farmland",)), (PRES, ("meadow",)), ([0x86C95E], ("park", "grass", "recreation_ground")), ([ACTIVITE], ("industrial", "commercial", "retail"))):
        for n, teinte in enumerate(teintes):
            g = unary_union([o["g"] for o in brut["land_use"] if o["class"] in classes and o["g"].area > 1500 and h32(o["id"]) % len(teintes) == n]
                            or [Polygon()]).simplify(4).buffer(0).difference(deja)
            couches.append((g, teinte, 0))
            deja = unary_union([deja, g])
    ville = unary_union([o["g"] for o in brut["land_use"] if o["class"] == "residential"]).simplify(6).buffer(0).difference(deja)
    couches.append((ville, 0xB4C795, 0))
    monde = REGION.buffer(LOIN * COTE, join_style="mitre").difference(CENTRE)
    couches.append((monde.difference(unary_union([deja, ville])), CAMPAGNE, 0))
    for i in range(-LOIN, COLONNES + LOIN):
        for j in range(-LOIN, RANGS + LOIN):
            carre = boite_du_carre(i, j).difference(CENTRE)
            if carre.is_empty:
                continue
            for g, couleur, haut in couches:
                for p in polygones(g.intersection(carre)):
                    if p.area < 60:
                        continue
                    t = cv.anneaux_et_triangles(p)
                    if t:
                        res.setdefault((i, j), {"b": [], "s": []})["s"].append([couleur, haut, [[round(v, 1) for v in a] for a in t[0]], t[1]])
    return res


# --- Raccord avec le centre --------------------------------------------------------------------------

def raccorder(fichier, brut):
    """Ouvre le bord sud du centre, et lui retire les bâtiments que ce bord coupait en deux : le sud les bâtit entiers."""
    with open(fichier) as f:
        ville = json.load(f)
    if "sud" in ville.get("secteurs", []):
        return
    coupes = [b["g"] for b in brut["buildings"] if b["g"].bounds[1] < Z0 - 0.3 and b["g"].bounds[3] > Z0 + 0.3 and abs(b["g"].centroid.x) < 800 and b["g"].area >= 9]
    nord = [g.intersection(CENTRE) for g in coupes]

    def coupe(x, z):
        return any(g.buffer(0.6).contains(Point(x, z)) for g in nord)

    gardes, retires = [], 0
    for p in ville["prismes"]:
        if p[0] == "x" and p[3] == 60 and min(p[4][0][1::2]) >= Z0 - 0.1:
            continue
        if p[0] == "b" and p[3] > 1.8:
            q = Polygon(list(zip(p[4][0][0::2], p[4][0][1::2]))).buffer(0)
            if any(q.intersection(g.buffer(0.7)).area > 0.9 * q.area for g in nord if g.distance(q) < 1):
                retires += 1
                continue
        gardes.append(p)
    ville["prismes"] = gardes
    ville["toits"] = [t for t in ville["toits"] if not coupe(sum(t[3][0::2]) / 4, sum(t[3][1::2]) / 4)]
    ville["cheminees"] = [c for c in ville["cheminees"] if not coupe(c[0], c[1])]
    # Les rails du centre prennent le dessin de ceux du sud, et la seconde voie de la gare continue.
    trams = [o["g"].intersection(CENTRE) for o in brut["segments"] if o["subtype"] == "rail" and o.get("class") == "tram" and o["g"].intersects(CENTRE)]
    connus = [LineString(list(zip(l[0::2], l[1::2]))) for l in ville["lignes"]["tram"]]
    neufs = [l for l in bout_a_bout([unary_union(trams).difference(unary_union(connus).buffer(0.3))]) if l.length > 5]
    ville["lignes"]["tram"] += [[r2(v) for p in l.coords for v in p] for l in neufs]
    voies = bout_a_bout(connus + neufs)
    s = cv.Sortie()
    s.prisme("s", 0x8A8F9C, cv.Y_TRAM, cv.Y_TRAM, unary_union([l.buffer(1.25) for l in voies]).intersection(CENTRE), simplifier=0.05)
    files = [v.offset_curve(e).buffer(0.05, cap_style="flat") for v in voies if v.length > 3 for e in (0.72, -0.72)]
    s.prisme("s", 0x4E5464, cv.Y_TRAM + 0.012, cv.Y_TRAM + 0.012, unary_union(files).intersection(CENTRE), simplifier=0.03)
    ville["prismes"] = [p for p in ville["prismes"] if p[1] != 0x8A8F9C or p[2] != cv.Y_TRAM] + s.prismes
    print("rails du centre :", round(sum(l.length for l in connus)), "m, plus", [round(l.length) for l in neufs], "m")
    ville["secteurs"] = ville.get("secteurs", []) + ["sud"]
    with open(fichier, "w") as f:
        json.dump(ville, f, ensure_ascii=False, separators=(",", ":"))
    print("bâtiments coupés par l'ancien bord :", len(coupes), "prismes retirés du centre :", retires)


def murs_du_bord():
    """Le bout du monde : quatre murs invisibles, ouverts sur le centre."""
    x0, z0, x1, z1 = REGION.bounds
    a, b = CENTRE.bounds[0], CENTRE.bounds[2]
    return [box(x0 - 2, z0 - 2, x0, z1 + 2), box(x1, z0 - 2, x1 + 2, z1 + 2), box(x0 - 2, z1, x1 + 2, z1 + 2),
            box(x0 - 2, z0 - 2, a, z0), box(b, z0 - 2, x1 + 2, z0)]


def main():
    dossier, centre, sortie = sys.argv[1:4]
    seuls = [tuple(int(v) for v in a.split("=")[1].split(",")) for a in sys.argv[4:] if a.startswith("--bloc=")]
    garder = next((a.split("=")[1] for a in sys.argv[4:] if a.startswith("--garder=")), None)
    brut = charger(dossier)
    for nom, liste in brut.items():
        D[nom] = Couche(liste)
    blocs = [(i, j) for i in range(math.ceil(COLONNES / BLOC)) for j in range(math.ceil(RANGS / BLOC))]
    resultats = {}
    if garder:
        os.makedirs(garder, exist_ok=True)
        for b in blocs:
            fichier = os.path.join(garder, "%d_%d.pkl" % b)
            if b not in seuls and os.path.exists(fichier):
                with open(fichier, "rb") as f:
                    resultats[b] = pickle.load(f)
    a_faire = [b for b in blocs if b not in resultats and (not seuls or b in seuls)]
    if a_faire:
        D["ilots"] = Couche(ilots(brut))
        with Pool(4) as p:
            for bloc, res in p.imap_unordered(travailler, a_faire):
                if isinstance(res, str):
                    sys.exit("Bloc %s : %s" % (bloc, res))
                resultats[bloc] = res
                if garder:
                    with open(os.path.join(garder, "%d_%d.pkl" % bloc), "wb") as f:
                        pickle.dump(res, f)
    if len(resultats) < len(blocs):
        print("blocs calculés", len(a_faire), "sur", len(blocs), ": il en manque pour faire la carte entière")
    carres, loin = {}, []
    for b in blocs:
        if b in resultats:
            carres.update(resultats[b][0])
            loin += resultats[b][1]
    ecrire(sortie, carres, silhouettes(loin, brut))
    if len(resultats) == len(blocs):
        raccorder(centre, brut)


def ecrire(sortie, carres, loin):
    presse = zstandard.ZstdCompressor(level=19)
    table = {"version": 1, "source": "© contributeurs OpenStreetMap (ODbL), via Overture Maps", "cote": COTE, "x0": X0, "z0": Z0,
             "colonnes": COLONNES, "rangs": RANGS, "bords": [[r2(v) for v in m.bounds] for m in murs_du_bord()], "carres": {}, "loin": {}}
    corps = bytearray()
    for cle, liste in (("carres", carres), ("loin", loin)):
        for (i, j), d in sorted(liste.items()):
            texte = json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode()
            petit = presse.compress(texte)
            table[cle]["%d_%d" % (i, j)] = [len(corps), len(petit), len(texte)]
            corps += petit
    tete = json.dumps(table, ensure_ascii=False, separators=(",", ":")).encode()
    with open(sortie, "wb") as f:
        f.write(struct.pack("<I", len(tete)) + tete + corps)
    print("carrés", len(carres), "taille", round(os.path.getsize(sortie) / 1e6, 2), "Mo, dépliés",
          round(sum(v[2] for v in table["carres"].values()) / 1e6, 1), "Mo, silhouettes", round(sum(v[1] for v in table["loin"].values()) / 1e6, 2), "Mo")


if __name__ == "__main__":
    main()
