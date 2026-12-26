"""Fabrique les quartiers autour du centre : le sud, de la gare jusqu'à Mûrs-Érigné (donnees/sud.bin), et l'ouest (ouest.bin).

Utilisation : python3 outils/fabriquer_sud.py dossier_brut dossier_ign donnees/angers_centre.json donnees/sud.bin
(ANGERS_ZONE=ouest pour l'ouest : les morceaux de la carte sont décrits dans etendue.py. Un morceau ne rebâtit rien de ce
que les autres ont déjà fait.)
Le dossier brut vient de `telecharger_overture.py dossier sud`, le dossier IGN de `ign/telecharger_plan.py`
et `ign/telecharger_images.py` : les hauteurs, les toits et l'âge des maisons (voir ign/batir.py). Il contient
aussi arbres.npz et clotures.npz, que `ign/relever_arbres.py` et `ign/relever_clotures.py` en tirent.
Pour ne refaire que quelques blocs de 640 m : `--garder=dossier` range chaque bloc calculé, et
`--bloc=colonne,rang` (à répéter) ne recalcule que ceux-là, les autres étant relus.
Dépendances : pip install shapely mapbox_earcut numpy compas_cgal zstandard

La région (34 km² au sud, 8 à l'ouest) est découpée en carrés de 320 m. Chaque carré est une petite ville au même format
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

import zstandard
from shapely import wkt as swkt
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import linemerge, polygonize, substring, unary_union
from shapely.prepared import prep
from shapely.strtree import STRtree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ign"))
import batir  # noqa: E402
import campagne  # noqa: E402
import construire_ville as cv  # noqa: E402
import etendue  # noqa: E402
import monuments_ouest as demeures  # noqa: E402
import monuments_sud as monuments  # noqa: E402
import numpy as np  # noqa: E402
import planter  # noqa: E402
import releve  # noqa: E402
import shapely  # noqa: E402
from etendue import CENTRE, COTE, X0, Z0, boite_du_carre  # noqa: E402
from planter import Obstacles  # noqa: E402

CARRES = etendue.ICI["carres"]                     # ceux que l'on bâtit
LOINTAINS = etendue.ICI["lointains"]               # ceux dont on fait la silhouette
REGION = etendue.region(CARRES)
FAITS = etendue.region(etendue.ICI["faits"]) if etendue.ICI["faits"] else Polygon()      # bâtis avant, comme le centre
DEJA = unary_union([CENTRE, FAITS])
MARGE = 70.0                                       # ce qu'un bloc regarde autour de lui
PATAUGER = 6.0                                     # jusqu'où l'on entre dans l'eau devant une plage (relief/fabriquer_terrain.py)
BLOC = 2                                           # un bloc de calcul fait 2 carrés sur 2
MONDE = etendue.region(LOINTAINS)                  # jusqu'où portent les silhouettes

# --- Couleurs du sol ------------------------------------------------------------------------------
JARDIN = 0x9CCB74
CAMPAGNE = 0xA6CB72
VILLE = 0xC8C3BA                                   # la même que dans le centre
ACTIVITE = 0xBEBAB0
BOIS = 0x6FA850
SABLE = 0xEEDDA8
PLAGE = 0xEADFC4       # les plages du lac de Maine : plus claires que les bancs de la Loire
TERRE = 0xCDB78C
EAU = 0x4FA6DC
GRAVIER = 0xBDB1A2

# Sols, du dessus vers le dessous : chacun s'arrête là où commence celui d'avant.
COUVERTS = [
    ("land_use", {"playground"}, 0xE6CF9C, 0),
    ("land_use", {"flowerbed"}, 0x7FC25A, 0),
    ("land", {"beach", "sand"}, PLAGE, 0),
    ("infra", {"parking"}, 0x7C8292, cv.STYLE_ROUTE),
    ("land_use", {"plaza", "pedestrian", "schoolyard"}, 0xE4D9C6, cv.STYLE_PAVES),
    ("land_use", {"cemetery"}, 0xC6CFAE, 0),
    ("land_use", {"allotments", "plant_nursery", "greenhouse_horticulture"}, 0xA9C06C, 0),
    ("champs", None, None, None),                  # leur couleur et leurs rangs : ign/campagne.py
    ("land_use", {"grass", "garden", "park", "village_green", "recreation_ground", "dog_park", "camp_site", "water_park"}, 0x86C95E, 0),
    ("land", {"scrub", "shrub", "shrubbery", "heath"}, 0x86B858, 0),
    ("land", {"wood", "forest"}, BOIS, 0),
    ("land", {"grass", "grassland", "wetland"}, 0x9ACB66, 0),
    ("land_use", {"construction", "brownfield", "greenfield", "landfill"}, 0xCDBB98, 0),
    ("land_use", {"school", "education", "college", "kindergarten", "hospital", "university"}, 0xCFC8B6, 0),
    ("land_use", {"industrial", "commercial", "retail", "railway", "works", "farmyard", "military", "military_school"}, ACTIVITE, 0),
]
RUES = {"motorway", "trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street"}
A_TROTTOIR = {"primary", "secondary", "tertiary", "residential", "unclassified"}
CHEMINS = {"track", "path", "bridleway"}

r2 = cv.r2
polygones = cv.polygones
h32 = cv.h32
choix = cv.choix


def carre_de(x, z):
    """Le carré (colonne, rang) qui contient ce point ; au bord, le plus proche."""
    c = (int((x - X0) // COTE), int((z - Z0) // COTE))
    if c in CARRES:
        return c

    def ecart(q):
        a, b = X0 + q[0] * COTE, Z0 + q[1] * COTE
        return max(a - x, x - a - COTE, 0.0) ** 2 + max(b - z, z - b - COTE, 0.0) ** 2

    return min(sorted(CARRES), key=ecart)


def forme_du_carre(i, j):
    """Le carré, sans ce que le centre en occupe."""
    return etendue.hors_du_centre(boite_du_carre(i, j))


def au_propre(g, pas=0.05):
    """Rien que des surfaces, sur une grille de `pas` mètres : les miettes d'une découpe font trébucher la suivante."""
    return shapely.set_precision(unary_union(polygones(g) or [Polygon()]), pas)


# --- Lecture ------------------------------------------------------------------------------------

def charger(dossier):
    """Les données brutes, en mètres, avec un index par couche."""
    cache = os.path.join(dossier, "local.pkl")
    if os.path.exists(cache):
        with open(cache, "rb") as f:
            return completer_les_rails(pickle.load(f))
    zone = MONDE.envelope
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
    if etendue.ZONE != "sud":
        return brut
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


# --- Les bâtiments ----------------------------------------------------------------------------------

def reunir_les_batiments(brut):
    """Tous les bâtiments, une seule fois chacun : la carte d'abord, puis ce que l'IGN est seul à connaître.

    Ce qui se chevauche est rogné ; ce que ni l'IGN ni le relevé laser ne voient est une erreur de la carte."""
    zone = REGION.buffer(MARGE + 10)
    liste = []
    for b in brut["buildings"]:
        source = 0 if "OpenStreetMap" in ((b.get("sources") or [{}])[0].get("dataset") or "") else 1
        if b.get("is_underground") or b["g"].area < 9 or (b.get("class") == "shelter" and b["g"].area < 25) or not b["g"].intersects(zone):
            continue
        liste.append((source, len(liste), b["id"], b.get("class") or "", b["nom"], b["g"]))
    connus = STRtree([l[5] for l in liste])
    rues = Obstacles([o["g"].buffer(cv.LARGEURS[o["class"]] / 2 - 0.5, cap_style="flat") for o in brut["segments"]
                      if o["subtype"] == "road" and o.get("class") in RUES and o["g"].intersects(zone) and o["g"].geom_type == "LineString"])
    for f in BAT.r.fiches:
        if f["g"].area < 12 or not f["g"].intersects(zone):
            continue
        for k, g in enumerate(polygones(f["g"])):
            couvert = unary_union([liste[i][5] for i in connus.query(g, predicate="intersects")]).intersection(g).area
            chaussee = rues.autour(g)
            if chaussee is not None and chaussee.intersection(g).area > 2.0:
                continue                                 # démolie pour élargir la rue, sans doute
            if g.area >= 12 and couvert < 0.25 * g.area:
                liste.append((2, len(liste), "%s %d" % (f["cleabs"], k), {"Serre": "greenhouse"}.get(f.get("nature"), ""), "", g))
    liste.sort(key=lambda l: l[:2])
    index = STRtree([l[5] for l in liste])
    res, retenus, combien = [], {}, [0, 0, 0]
    for no, (source, _, ident, classe, nom, g) in enumerate(liste):
        gene = [retenus[k] for k in index.query(g, predicate="intersects") if k in retenus]
        if gene:
            deja = unary_union(gene)
            commun = g.intersection(deja).area
            if commun > 0.5 * g.area:
                continue
            if commun > 0.5:
                g = g.difference(deja.buffer(0.05)).buffer(0)
        g = max(polygones(g), key=lambda q: q.area, default=None)
        if g is None or g.area < 9:
            continue
        fiche = BAT.r.fiche(g)
        nature = (fiche or {}).get("nature") or ""
        serre = classe == "greenhouse" or (nature == "Serre" and classe in ("", "service", "farm_auxiliary", "agricultural"))
        if BAT.fantome(g, fiche, source == 0, serre):
            combien[0] += 1
            continue
        eglise = classe in ("church", "chapel", "cathedral") or nom.startswith(("Église Saint", "Basilique")) or (nature in ("Eglise", "Chapelle") and classe in ("", "religious"))
        combien[1] += source == 2
        combien[2] += serre
        retenus[no] = g
        res.append({"g": g, "fiche": fiche, "classe": classe, "nom": nom, "graine": h32(ident), "serre": serre, "eglise": eglise and not serre})
    print("bâtiments", len(res), "dont", combien[1], "que seul l'IGN connaît et", combien[2], "serres ;", combien[0], "fantômes écartés")
    return res


def etudier(k):
    m = MAISONS[k]
    volumes = BAT.volumes(m["g"], m["fiche"])
    return k, volumes, BAT.facade(m["g"], m["fiche"], volumes, m["classe"], m["nom"], m["graine"], civil=m["classe"] in batir.CIVILS)


def mesurer_les_batiments():
    """Les volumes de chaque bâtiment, lus dans le relevé, et l'allure de ses murs."""
    with Pool(4) as p:
        for k, volumes, facade in p.imap_unordered(etudier, range(len(MAISONS)), chunksize=100):
            m = MAISONS[k]
            m["volumes"], m["facade"] = volumes, facade
            # Une maison : elle a un jardin, un portail et son allée.
            m["maison"] = m["g"].area < 330 and not (m["serre"] or m["eglise"] or facade[2] or facade[3]) and facade[0] % 8 not in (cv.MODERNE, cv.BARRE, cv.MONUMENTAL)


def voisiner():
    """Numérote les volumes, et retient ce que chaque mur peut avoir devant lui."""
    global VOISINS
    formes, hauteurs = [], []
    for m in MAISONS:
        m["numeros"] = list(range(len(formes), len(formes) + len(m["volumes"])))
        formes += [c.poly for c in m["volumes"]]
        hauteurs += [c.h for c in m["volumes"]]
    zone = REGION.buffer(MARGE + 30)
    VOISINS = batir.Voisinage(formes, hauteurs, [o["g"] for o in D["segments"].liste if o["subtype"] == "road" and o["g"].geom_type == "LineString"
                                                 and o.get("class") in RUES | {"pedestrian", "service", "unknown"} and o["g"].intersects(zone)])


# --- Un bloc de quelques carrés --------------------------------------------------------------------

class Bloc:
    def __init__(self, bi, bj):
        self.carres = [(i, j) for i in range(bi * BLOC, (bi + 1) * BLOC) for j in range(bj * BLOC, (bj + 1) * BLOC) if (i, j) in CARRES]
        self.zone = unary_union([forme_du_carre(*c) for c in self.carres])
        self.large = self.zone.buffer(MARGE, join_style="mitre")
        self.alea = random.Random(bi * 1009 + bj * 9176)
        self.s = cv.Sortie()
        self.toitures = []
        self.loin = []
        self.chez = {}                                    # les pièces d'un bâtiment, et le carré où il habite

    # -- Outils
    def a_moi(self, x, z):
        p = Point(x, z)
        return carre_de(x, z) in self.carres and (REGION.contains(p) or not DEJA.contains(p))

    def sol(self, geom, couleur, y, style=0, type_="s", simplifier=0.3):
        """Un sol, coupé au bord des carrés : chacun se dessine seul."""
        if geom is None or geom.is_empty:
            return
        if simplifier:
            geom = geom.simplify(simplifier, preserve_topology=True).buffer(0)
        for c in self.carres:
            morceau = geom.intersection(forme_du_carre(*c))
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
                if demeures.pont_de_fer(p):
                    continue                                       # lui, c'est son treillis qui le borde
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
            u = au_propre(unary_union([g for g in geoms if not g.is_empty]).intersection(self.large), 0.004)
            reste = au_propre(u.difference(deja).buffer(-0.02).buffer(0.02), 0.004) if not u.is_empty else u
            if reste.is_empty:
                return
            self.sol(reste, couleur, y, style)
            if nom:
                self.par_sorte[nom] = unary_union([self.par_sorte.get(nom, Polygon()), reste])
            pris.append(u)
            deja = au_propre(deja.union(u), 0.004)

        if not self.sable.is_empty:
            etendre([self.sable], SABLE, 0, 0.06, "sable")
        self.terrains()
        for couche, classes, couleur, style in COUVERTS:
            groupes = {}
            if couche == "champs":
                for o in D["champs"].dans(self.large):
                    groupes.setdefault((o["couleur"], o["style"], o["nom"]), []).append(o["g"])
                for (teinte, rangs, nom), geoms in sorted(groupes.items()):
                    etendre(geoms, teinte, rangs, 0.04, nom)
                continue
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
        self.batiments = D["maisons"].dans(self.large)
        self.maisons = [(m["g"], m["graine"]) for m in self.batiments if m["maison"]]
        self.bati = unary_union([m["g"] for m in self.batiments]) if self.batiments else Polygon()
        self.occupe = unary_union([self.bati, monuments.ROCHE]) if monuments.ROCHE.intersects(self.large) else self.bati

    def murs(self, no, poly, couleur, y0, y1, style, famille, sans_dessus=False):
        avant = len(self.s.prismes)
        self.s.prisme("b", couleur, y0, y1, poly, style=style, famille=famille)
        if style & cv.STYLE_FENETRES:
            VOISINS.habiller(self.s.prismes[avant:], no, y1)
        if sans_dessus:
            for p in self.s.prismes[avant:]:
                p[5] = []

    def silhouette(self, poly, h, toit, mur, couleur_toit):
        """Ce qu'on en voit de très loin ; les remises n'y comptent pas."""
        rect = poly.minimum_rotated_rectangle
        if rect.geom_type != "Polygon" or (poly.area < 34 and h < 5):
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
        s = self.s
        tas = (s.prismes, s.toits, self.toitures, s.fleches, s.cheminees)
        for m in self.batiments:
            c = m["g"].centroid
            carre = carre_de(c.x, c.y)
            if carre not in self.carres or not m["g"].intersects(REGION) or m["g"].intersects(FAITS):
                continue                                 # à cheval sur un morceau déjà bâti, il y est tout entier
            avant = [len(t) for t in tas]
            self.batiment(m)
            # À cheval sur deux carrés, un bâtiment reste entier : ses murs et son toit vont dans le même.
            for t, n in zip(tas, avant):
                self.chez.update((id(piece), carre) for piece in t[n:])

    def batiment(self, m):
        poly, graine, fiche = m["g"], m["graine"], m["fiche"]
        if "demeure" in m:
            demeures.batir(self, m)
            return
        if any(o["g"].buffer(1.0).contains(poly.centroid) for o in D["chateaux_eau"].dans(poly)):
            return                      # scripts/grands_reperes.gd le dessine : on le voit de trop loin pour le laisser aux quartiers
        if m["eglise"]:
            BAT.eglise(self, poly, graine)
            return
        if m["nom"] in monuments.MONUMENTS:
            monuments.MONUMENTS[m["nom"]](self, m["numeros"][0], poly, graine)
            return
        if m["serre"]:
            BAT.serre(self, poly, fiche, graine)
            return
        # Une boutique : la carte ou l'IGN le disent ; dans une grande rue, il s'en cache d'autres.
        services = fiche is not None and "Commercial et services" in (fiche.get("usage_1"), fiche.get("usage_2"))
        grande_rue = len(self.index_grandes.query(poly, predicate="dwithin", distance=7.0)) > 0
        commerce = m["classe"] == "retail" or (services and grande_rue) or (grande_rue and graine % 10 < 2)
        BAT.batir(self, m["numeros"], m["volumes"], fiche, m["facade"], graine, commerce=commerce)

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
            g = i["g"].intersection(REGION).difference(self.mouille).difference(monuments.ROCHE).difference(demeures.ECARTS)
            for l in getattr(g, "geoms", [g]):
                if l.geom_type != "LineString" or l.length < 0.4:
                    continue
                for bout in self.couper(l, 80):
                    m = bout.interpolate(0.5, normalized=True)
                    if self.a_moi(m.x, m.y):
                        s.prisme("b", couleur, 0, h, bout.buffer(prof / 2, cap_style="flat", join_style="mitre"), simplifier=0.08)
        self.barrieres = unary_union(existantes) if existantes else Polygon()
        self.border_les_jardins()
        # Les vignes et les vergers, rang par rang ; un passage tous les cinquante mètres.
        for o in D["champs"].dans(self.zone):
            if o["sorte"] not in campagne.ECARTS:
                continue
            large, haut, teintes = (0.24, 1.4, cv.HAIES[1::2]) if o["sorte"] == campagne.VIGNE else (0.55, 2.7, cv.HAIES[:3])
            libre = Obstacles([l.buffer(w / 2 + 1.6) for l, w, c in self.rues if l.intersects(o["g"])] + [m["g"].buffer(1.5) for m in self.batiments if m["g"].intersects(o["g"])]
                              + polygones(self.eau) + [monuments.ROCHE.buffer(1.5)])
            for rang in campagne.rangs(o, self.zone):
                rang = libre.degager(rang)
                for l in getattr(rang, "geoms", [rang]):
                    if l.geom_type != "LineString" or l.length < 5:
                        continue
                    for bout in self.couper(l, 50):
                        bout = substring(bout, 1.1, bout.length - 1.1)
                        m = bout.interpolate(0.5, normalized=True)
                        if bout.length > 2 and self.a_moi(m.x, m.y) and REGION.contains(m):
                            s.prisme("b", choix(teintes, h32("%d %d" % (m.x // 3, m.y // 3))), 0, haut, bout.buffer(large, cap_style="flat"), simplifier=0)

    def ouvrir_les_portails(self, rue):
        """Une allée par maison, du trottoir à la porte. Elle coupe la haie ou le mur qu'elle traverse."""
        s = self.s
        self.allees = []
        index = STRtree([c["g"] for c in rue] or [Point(1e9, 1e9)])
        for poly, graine in self.maisons:
            c = poly.centroid
            k = index.query_nearest(c, max_distance=36.0)
            if len(k) == 0:
                continue
            # En face de la maison, un peu d'un côté ou de l'autre.
            l = rue[k[0]]["g"]
            porte = l.interpolate(min(max(l.project(c) + (graine >> 4) % 5 - 2, min(1.6, l.length / 2)), max(l.length - 1.6, l.length / 2)))
            cible = poly.exterior.interpolate(poly.exterior.project(porte))
            d = porte.distance(cible)
            if not 1.0 < d < 28.0:
                continue
            ux, uz = (cible.x - porte.x) / d, (cible.y - porte.y) / d
            allee = LineString([(porte.x - ux * 1.2, porte.y - uz * 1.2), cible]).buffer(1.35, cap_style="flat")
            if allee.intersection(self.bati).area > 1.5 or allee.intersects(self.eau):
                continue
            self.allees.append(allee)
            if self.a_moi(c.x, c.y) and REGION.contains(c):
                s.prisme("s", choix([0xD8CCB2, 0xCFC6B6, 0xC9B79C], graine >> 2), 0.05, 0.05, allee.difference(self.sans_allee), simplifier=0)
                if d > 9.5 and graine % 5 == 0 and self.a_moi(porte.x, porte.y):
                    s.objet("voiture_garee", porte.x + ux * 3.6, porte.y + uz * 3.6, math.atan2(uz, ux))

    def border_les_jardins(self):
        """Les haies et les murs relevés le long du cadastre (ign/relever_clotures.py), avec un portail par maison."""
        s = self.s
        pieces = [c for c in D["clotures"].dans(self.large)]
        self.sans_allee = unary_union([self.chaussee, self.trottoir, self.a_pied, self.eau])
        self.ouvrir_les_portails([c for c in pieces if c["cote"]])
        gene = [l.buffer(w / 2 + (0.35 if c not in cv.PIETONS and c not in CHEMINS else 0.4)) for l, w, c in self.rues]
        gene += [m["g"].buffer(0.08) for m in self.batiments] + polygones(self.eau) + polygones(self.barrieres.buffer(0.9))
        gene += [a.buffer(0.12) for a in self.allees] + [l.buffer(1.7) for l in self.trams] + [l.buffer(2.3) for l in self.rails]
        gene = Obstacles(gene + polygones(demeures.ECARTS))
        index = STRtree([m[0] for m in self.maisons] or [Point(1e9, 1e9)])
        lots, pris = {}, set()
        for c in sorted(pieces, key=lambda c: (-(c["sorte"] > 0), -c["g"].length)):
            l, sorte, h = c["g"], c["sorte"], c["h"]
            m = l.interpolate(0.5, normalized=True)
            if not self.a_moi(m.x, m.y) or not REGION.contains(m):
                continue
            k = index.query_nearest(m, max_distance=26.0)
            graine = self.maisons[k[0]][1] if len(k) else h32("%d %d" % (m.x // 40, m.y // 40))
            if sorte == 0:
                # Du ciel, une grille ou un petit muret ne se voient pas : devant une maison, il y en a souvent.
                if not c["cote"] or len(k) == 0 or (graine >> 15) % 10 > 6:
                    continue
                sorte, h = (3, 1.05) if (graine >> 15) % 10 < 3 else (2, 0.55)
            elif sorte == 2 and l.length < 1.6:
                continue                                 # un perron, un coffre, une voiture
            if c["cote"]:
                # Le trottoir du jeu est parfois plus large que le vrai : la clôture recule d'autant.
                k = self.index_rues.query_nearest(m, max_distance=16.0)
                if len(k) and self.rues[k[0]][2] in A_TROTTOIR:
                    axe, large, _ = self.rues[k[0]]
                    q = axe.interpolate(axe.project(m))
                    d = m.distance(q)
                    manque = large / 2 + 1.85 - d
                    if manque > 1.8:
                        continue
                    if manque > 0 and d > 0.5:
                        l = translate(l, (m.x - q.x) / d * manque, (m.y - q.y) / d * manque)
            # Le cadastre dessine parfois deux limites côte à côte : une seule clôture suffit.
            pas = [l.interpolate(t) for t in np.arange(0.5, l.length, 1.0)] or [m]
            cases = [(round(p.x), round(p.y)) for p in pas]
            if sum(q in pris for q in cases) > 0.5 * len(cases):
                continue
            pris.update((x + a, z + b) for x, z in cases for a in (-1, 0, 1) for b in (-1, 0, 1) if a == 0 or b == 0)
            # Une même teinte pour toutes les clôtures d'une maison ; les morceaux de même allure se soudent.
            allure = (sorte, round(min(h, 3.3) * 2.5) / 2.5 if sorte < 3 else h, graine % 97 if sorte > 1 else graine % 4)
            lots.setdefault(allure, []).append(gene.degager(l))
        self.haies = []
        for (sorte, h, g), lignes in sorted(lots.items()):
            for l in bout_a_bout([q for l in lignes for q in getattr(l, "geoms", [l]) if q.geom_type == "LineString" and q.length > 0.7]):
                for bout in self.couper(l.simplify(0.12), 60):
                    if bout.length < 0.8:
                        continue
                    if sorte == 1:
                        self.haies.append(bout)
                        s.prisme("b", cv.HAIES[g], 0, max(h, 0.8), bout.buffer(0.42 if h < 2 else 0.55, cap_style="flat", join_style="mitre"), simplifier=0)
                    elif sorte == 2:
                        # Pierre, enduit, claustra de bois ou panneaux de tôle.
                        teinte = (0xE6DCC8 if g % 10 < 5 else 0xF0E8D6 if g % 10 < 7 else [0xB98F68, 0xA87F5C][g % 2] if g % 10 < 9 else 0x7C8A73) if h > 0.8 else 0xE6DCC8
                        s.prisme("b", teinte, 0, min(max(h, 0.5), 2.6), bout.buffer(0.13, cap_style="flat", join_style="mitre"), simplifier=0)
                    else:
                        s.prisme("b", cv.GRIS_GRILLE, 0, h, bout.buffer(0.07, cap_style="flat", join_style="mitre"), simplifier=0)

    # -- Plantes
    def poser_les_plantes(self):
        """Les arbres et les buissons relevés par l'IGN, à leur place ; quelques fleurs au pied des maisons."""
        s, alea = self.s, self.alea
        voies = [l.buffer(1.9) for l in self.trams] + [l.buffer(2.6) for l in self.rails]
        murs = polygones(self.barrieres.buffer(0.3))
        durs = [m["g"].buffer(0.55) for m in self.batiments] + [l.buffer(w / 2 + 0.45) for l, w, c in self.rues if c not in cv.PIETONS and c not in CHEMINS]
        durs = Obstacles(durs + polygones(self.eau) + voies + murs + self.allees + [p.buffer(0.6) for p in self.piscines])
        x0, z0, x1, z1 = self.zone.bounds
        # Entre les rangs d'un verger, le relevé prend chaque pommier pour un arbre : ils sont déjà dessinés.
        cultives = unary_union([o["g"] for o in D["champs"].dans(self.zone) if o["sorte"] in campagne.ECARTS] or [Polygon()]).buffer(0.5)
        qui = PLANTEUR.dans(x0, z0, x1, z1)
        qui = qui[~(shapely.contains_xy(cultives, PLANTEUR.pts[qui]) & (PLANTEUR.h[qui] < 6.5))]
        arbres = PLANTEUR.poser(qui, durs, Obstacles([l.buffer(0.75, quad_segs=2) for l in self.lignes_a_pied()]))
        arbres = [a for a in arbres if self.a_moi(a[0], a[1]) and REGION.contains(Point(a[0], a[1]))]
        s.arbres += arbres
        # Les fleurs, que le relevé ne sait pas reconnaître.
        gene = [self.occupe.buffer(1.0), self.chaussee.buffer(0.6), self.a_pied.buffer(0.5), self.chemins.buffer(0.5), self.eau.buffer(0.6), self.trottoir.buffer(0.15)]
        gene += voies + self.allees + [p.buffer(1.4) for p in self.piscines] + murs + [cultives]
        gene += [o["g"].buffer(0.3) for o in D["land_use"].dans(self.large) if o["class"] in ("pitch", "track", "playground")]
        serre = prep(unary_union(gene + [l.buffer(0.95) for l in self.haies]))
        poses = {}

        def place(x, z, d):
            """Vrai si rien n'est planté à moins de d mètres."""
            ci, cj = int(x // 6), int(z // 6)
            r = int(d // 6) + 1
            for a in range(ci - r, ci + r + 1):
                for b in range(cj - r, cj + r + 1):
                    if any((x - p[0]) ** 2 + (z - p[1]) ** 2 < d * d for p in poses.get((a, b), ())):
                        return False
            poses.setdefault((ci, cj), []).append((x, z))
            return True

        for a in arbres:
            poses.setdefault((int(a[0] // 6), int(a[1] // 6)), []).append((a[0], a[1]))

        def semer(geom, aire, ecart, tailles, plante):
            """Environ une plante tous les `aire` mètres carrés, à `ecart` mètres au moins l'une de l'autre."""
            for p in polygones(geom.intersection(self.zone)):
                if p.area < aire * 0.5:
                    continue
                ax, az, bx, bz = p.bounds
                dedans = prep(p)
                pas = math.sqrt(aire)
                x = ax + alea.random() * pas
                while x < bx:
                    z = az + alea.random() * pas
                    while z < bz:
                        q = (x + alea.uniform(-0.42, 0.42) * pas, z + alea.uniform(-0.42, 0.42) * pas)
                        if dedans.contains(Point(q)) and not serre.contains(Point(q)) and self.a_moi(*q) and REGION.contains(Point(q)) and place(q[0], q[1], ecart):
                            s.vegetation.append([r2(q[0]), r2(q[1]), round(alea.uniform(*tailles), 2), plante(alea)])
                        z += pas
                    x += pas

        semer(self.par_sorte.get("flowerbed", Polygon()), 6, 1.0, (0.6, 1.0), lambda a: 3)
        # Les buissons relevés, en dehors des haies déjà dessinées.
        for x, z, h in PLANTEUR.buissons(x0, z0, x1, z1):
            if self.a_moi(x, z) and REGION.contains(Point(x, z)) and not serre.contains(Point(x, z)) and place(x, z, 1.7):
                g = int(abs(x * 5.0) * 7919 + abs(z * 5.0) * 104729)
                s.vegetation.append([r2(x), r2(z), round(min(max(h / 1.05, 0.8), 2.1), 2), (g >> 3) % 6 if g % 7 == 0 and h < 1.5 else (g >> 3) % 3])
        for poly, graine in self.maisons:
            if graine % 2:
                continue
            p = poly.exterior.interpolate(((graine >> 3) % 100) / 100, normalized=True)
            c = poly.centroid
            d = math.dist((p.x, p.y), (c.x, c.y)) or 1.0
            x, z = p.x + (p.x - c.x) / d * 1.7, p.y + (p.y - c.y) / d * 1.7
            if not serre.contains(Point(x, z)) and self.a_moi(x, z) and place(x, z, 1.2):
                s.vegetation.append([r2(x), r2(z), round(0.5 + (graine >> 6) % 50 / 100, 2), 3 + (graine >> 2) % 3])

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
    def lignes_a_pied(self):
        """Où marchent les passants : les chemins, et le milieu de chaque trottoir. À la campagne (depuis la v56, donc pas au
        sud), les chemins de terre, et l'herbe au bord des petites routes."""
        champs = etendue.ZONE != "sud"
        lignes = [l for l, w, c in self.rues if c in ("footway", "pedestrian", "path", "living_street", "cycleway") or champs and c == "track"]
        villes = unary_union([o["g"] for o in D["ilots"].dans(self.large) if o["sorte"] != "campagne"] or [Polygon()]).buffer(4)
        for l, w, c in self.rues:
            if c in A_TROTTOIR:
                for cote in (1, -1):
                    lignes.append(l.offset_curve(cote * (w / 2 + 1.25)).intersection(villes))
                    if champs and c in ("residential", "unclassified"):
                        lignes.append(l.offset_curve(cote * (w / 2 + 0.8)).difference(villes))
        return [g for l in lignes if not l.is_empty for g in getattr(l, "geoms", [l]) if g.geom_type == "LineString"]

    def tracer_les_passages(self):
        lignes = self.lignes_a_pied()
        gene = unary_union([self.occupe.buffer(0.35), self.mouille])
        res = {}
        simples = [g.difference(gene) for l in lignes if not l.is_empty for g in getattr(l, "geoms", [l]) if g.geom_type == "LineString"]
        fusion = MultiLineString(bout_a_bout(simples))
        for c in self.carres:
            coupe = fusion.intersection(forme_du_carre(*c))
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
        # L'eau arrête les pas, sauf sur les ponts ; devant une plage, on y entre jusqu'aux genoux.
        plage = self.par_sorte.get("beach", Polygon())
        self.sol(self.eau.buffer(-0.3).difference(self.ponts).difference(plage.buffer(PATAUGER)), 0, 3, type_="x")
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


D = {}                       # les couches de la carte, et « maisons »
MAISONS = []                 # tous les bâtiments : contour, fiche de l'IGN, volumes
BAT = VOISINS = None         # ce qui les monte, et ce qu'il y a devant leurs murs
PLANTEUR = None              # les arbres relevés


def travailler(bloc):
    try:
        return bloc, Bloc(*bloc).construire()
    except Exception:
        import traceback
        return bloc, traceback.format_exc()


# --- Silhouettes ------------------------------------------------------------------------------------

def silhouettes(bati, brut, ign):
    """Pour chaque carré, et tout autour de la région : [x, z, demi-longueur, demi-largeur, angle, mur, toit, couleurs]."""
    res = {}

    def ajouter(f):
        x, z, a, b, angle, h, toit, mur, couleur = f
        i, j = math.floor((x - X0) / COTE), math.floor((z - Z0) / COTE)
        res.setdefault((i, j), {"b": [], "s": []})["b"].append(
            [round((x - X0 - i * COTE) * 10), round((z - Z0 - j * COTE) * 10), round(a * 10), round(b * 10), round(math.degrees(angle)),
             round(h * 10), round(toit * 10), mur, couleur])

    for f in bati:
        ajouter(f)
    # Hors de la région, et tout autour du centre : rien ne s'y visite, une boîte suffit.
    monde = prep(MONDE)
    ville = []
    for f in BAT.r.fiches:
        g, c = f["g"], f["g"].centroid
        if REGION.contains(c) or CENTRE.buffer(2).contains(c) or not monde.contains(c) or (FAITS.contains(c) and g.intersects(REGION)):
            continue
        ville.append(g)
        rect = g.minimum_rotated_rectangle
        if rect.geom_type != "Polygon" or g.area < (45 if CENTRE.distance(c) < 900 else 70):
            continue
        k, graine = list(rect.exterior.coords)[:4], h32(f["cleabs"])
        a, l = math.dist(k[0], k[1]), math.dist(k[1], k[2])
        u = (k[0], k[1]) if a >= l else (k[1], k[2])
        # Une forme en L ou en T remplit mal son rectangle.
        plein = math.sqrt(min(1.0, g.area / max(rect.area, 1.0)))
        matiere = str(f.get("materiaux_de_la_toiture") or "0")[:1]
        plat = g.area > 450 or matiere in ("3", "4")
        h = float(f.get("hauteur") or 0) or float(f.get("nombre_d_etages") or 0) * 3.0 or 4.0 + graine % 3
        ajouter((c.x, c.y, max(a, l) / 2, min(a, l) / 2 * plein, math.atan2(u[1][1] - u[0][1], u[1][0] - u[0][0]) % math.pi, h, 0.0 if plat else min(a, l) * 0.34,
                 choix(cv.CREPIS + cv.TUFFEAU, graine >> 3), cv.TERRASSE if plat else choix(cv.TUILES if matiere == "1" else cv.ARDOISE, graine >> 5)))
    # Les sols vus de loin, du dessus vers le dessous : (couleur, hauteur de la masse, formes, écart à combler, à rogner).
    global SOLS_LOIN
    routes = [(o, float(o.get("largeur_de_chaussee") or 5.0), int(o.get("importance") or 6)) for o in campagne.lire(ign, "troncon_de_route", MONDE.difference(REGION))
              if o["g"].geom_type == "LineString" and not o.get("fictif") and str(o.get("position_par_rapport_au_sol")) in ("0", "1")
              and o["nature"] not in ("Sentier", "Chemin", "Escalier", "Route empierrée")]
    rues = [o["g"].buffer(max(l, 5.0) / 2 + (1.5 if n < 4 else 0.0), cap_style="square", quad_segs=1) for o, l, n in routes if n <= (5 if CENTRE.distance(o["g"]) < 700 else 3)]
    dehors = unary_union([REGION, CENTRE])

    def usage(classes):
        return [o["g"].simplify(4).buffer(0) for o in brut["land_use"] if o["class"] in classes and o["g"].area > 1500]

    sols = [(SABLE, 0, [w["g"].simplify(4) for w in brut["water"] if w["class"] == "shoal"], 0, 0),
            (EAU, 0, [w["g"].simplify(4).buffer(0) for w in brut["water"] if "Polygon" in w["g"].geom_type and w["class"] != "shoal" and w["g"].area > 600], 0, 0)]
    sols += [(couleur, haut, polygones(g), 0, 0) for g, couleur, haut in monuments.roche_au_loin()]
    sols.append((0x7A8090, 0, [q for g in rues for q in polygones(g.difference(dehors))], 0, 0))
    sols.append((BOIS, 9, [o["g"].simplify(3).buffer(0) for o in brut["land"] if o["class"] in ("wood", "forest") and o["g"].area > 900], 4, 4))
    sols += [(couleur, 0, [g.simplify(4).buffer(0) for g in formes], 0, 0) for couleur, formes in campagne.au_loin(brut, ign, MONDE)]
    sols += [(0x86C95E, 0, usage(("park", "grass", "recreation_ground")), 0, 0), (ACTIVITE, 0, usage(("industrial", "commercial", "retail")), 0, 0), (0xB4C795, 0, usage(("residential",)), 0, 0)]
    # La ville au loin : là où les maisons se touchent presque.
    sols.append((0xBCC8A4, 0, ville, 24, 14))
    SOLS_LOIN = [(couleur, haut, formes, STRtree(formes), plus, moins) for couleur, haut, formes, plus, moins in sols if formes]
    cases = sorted(LOINTAINS)
    with Pool(4) as p:
        for case, morceaux in p.imap_unordered(sols_au_loin, cases, chunksize=8):
            if morceaux:
                res.setdefault(case, {"b": [], "s": []})["s"] = morceaux
    return {c: d for c, d in res.items() if c in LOINTAINS}


SOLS_LOIN = []


def sols_au_loin(case):
    """Les sols d'un carré vu de loin, en puzzle."""
    carre = boite_du_carre(*case).difference(CENTRE)
    if carre.is_empty:
        return case, []
    res, deja = [], monuments.ROCHE if monuments.ROCHE.intersects(carre) else Polygon()
    for n, (couleur, haut, formes, index, plus, moins) in enumerate(SOLS_LOIN + [(CAMPAGNE, 0, [carre], None, 0, 0)]):
        large = carre.buffer(plus + 4, join_style="mitre") if plus else carre
        ici = [carre] if index is None else [formes[k].intersection(large) for k in index.query(large, predicate="intersects")]
        if not ici:
            continue
        g = unary_union([q.buffer(plus, quad_segs=1) for q in ici] if plus else ici)
        g = au_propre((g.buffer(-moins, quad_segs=1).simplify(5) if moins else g).intersection(carre))
        roche = haut and couleur != BOIS
        for p in polygones(g if roche else g.difference(deja).buffer(0)):
            t = cv.anneaux_et_triangles(p) if p.area > 60 else None
            if t:
                res.append([couleur, haut, [[round(v, 1) for v in a] for a in t[0]], t[1]])
        deja = au_propre(deja.union(g))
    return case, res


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


def main():
    global BAT, MAISONS, PLANTEUR
    dossier, ign, centre, sortie = sys.argv[1:5]
    seuls = [tuple(int(v) for v in a.split("=")[1].split(",")) for a in sys.argv[5:] if a.startswith("--bloc=")]
    garder = next((a.split("=")[1] for a in sys.argv[5:] if a.startswith("--garder=")), None)
    brut = charger(dossier)
    campagne.completer(brut, ign, MONDE, REGION)
    if etendue.ZONE == "ouest":
        brut["segments"] = brut["segments"] + demeures.chemins()
    BAT = batir.Batisseur(ign)
    for nom, liste in brut.items():
        D[nom] = Couche(liste)
    blocs = sorted({(i // BLOC, j // BLOC) for i, j in CARRES})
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
        D["champs"] = Couche(campagne.champs(brut, ign, REGION.buffer(MARGE + 10), (releve.X0, releve.Z0)))
        D["chateaux_eau"] = Couche([o for o in campagne.lire(ign, "reservoir", REGION) if o["nature"] == "Château d'eau"])
        # Pour quelques blocs, les mesures du dernier passage servent encore.
        mesures = os.path.join(garder, "maisons.pkl") if garder else ""
        if seuls and os.path.exists(mesures):
            with open(mesures, "rb") as f:
                MAISONS = pickle.load(f)
        else:
            MAISONS = reunir_les_batiments(brut)
            mesurer_les_batiments()
            if garder:
                with open(mesures, "wb") as f:
                    pickle.dump(MAISONS, f)
        if etendue.ZONE == "ouest":
            MAISONS = demeures.corriger(MAISONS)
        voisiner()
        D["maisons"] = Couche(MAISONS)
        PLANTEUR = planter.Planteur(os.path.join(ign, "arbres.npz"), campagne.foret(ign, ("Forêt fermée de conifères",)), campagne.foret(ign, ("Peupleraie",)))
        D["clotures"] = Couche([{"g": LineString([(m[0], m[1]), (m[2], m[3])]), "sorte": int(m[4]), "h": float(m[5]), "cote": int(m[6])}
                                for m in np.load(os.path.join(ign, "clotures.npz"))["murs"].astype(float) if m[4] or m[6]])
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
    ecrire(sortie, carres, silhouettes(loin, brut, ign))
    if len(resultats) == len(blocs) and etendue.ZONE == "sud":
        raccorder(centre, brut)                          # à l'ouest, le centre est déjà posé sur le relief : relief/ouvrir_le_centre.py


def ecrire(sortie, carres, loin):
    presse = zstandard.ZstdCompressor(level=19)
    table = {"version": 1, "source": "© contributeurs OpenStreetMap (ODbL), via Overture Maps ; IGN, BD TOPO, LiDAR HD et BD ORTHO (Licence Ouverte 2.0)", "cote": COTE, "x0": X0, "z0": Z0,
             "colonnes": max(i for i, _ in CARRES) + 1, "rangs": max(j for _, j in CARRES) + 1,
             "bords": etendue.bords(CARRES | etendue.ICI["faits"]), "carres": {}, "loin": {}}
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
