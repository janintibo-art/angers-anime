"""Convertit les données brutes (Overture Maps / OpenStreetMap) du centre
d'Angers en un fichier compact lu par Godot : donnees/angers_centre.json.

Utilisation : python3 outils/construire_ville.py dossier_brut donnees/angers_centre.json
Dépendances : pip install shapely mapbox_earcut numpy

Repère Godot : X vers l'est, Z vers le sud, Y vers le haut, en mètres.
"""
import json
import math
import sys
import zlib

import mapbox_earcut as earcut
import numpy as np
from shapely import wkt as swkt
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import substring, unary_union

# Zone du centre-ville : château, cathédrale, Ralliement, la Maine et la Doutre.
OUEST, EST, SUD, NORD = -0.5665, -0.5455, 47.4650, 47.4760
LON0 = (OUEST + EST) / 2
LAT0 = (SUD + NORD) / 2
MX = 111320.0 * math.cos(math.radians(LAT0))
MZ = 110950.0

# Hauteurs des couches au sol (en mètres) pour éviter le scintillement.
Y_PELOUSE = 0.04
Y_PLACE = 0.08
Y_EAU = 0.10
Y_ROUTE = 0.12
Y_PIETON = 0.16
Y_TRAM = 0.20
Y_PONT = 0.11         # juste au-dessus de l'eau : la chaussée et les trottoirs passent dessus

TUFFEAU = [0xEFE6D2, 0xE8DCC3, 0xF3ECDC, 0xE2D6C0, 0xECE0CC, 0xF1E9D8, 0xE9DDBE, 0xDCD3C2, 0xF5F0E6, 0xE6D4B4, 0xD9CDB8, 0xEDE3DA]
PASTEL = [0xF2DAD2, 0xF2E6BF, 0xDDE4EA, 0xE6EDD8, 0xEADCEA]
ARDOISE = [0x4A5670, 0x3F4A63, 0x566380, 0x48536B]
PIERRE_EGLISE = 0xE9E1CF
SCHISTE = 0x6B5D63
VERT_HAIE = 0x5E9E45
HAIES = [VERT_HAIE, 0x6DAA4C, 0x4F8F3E, 0x79B255]      # les mêmes que dans constructeur_ville.gd, qui y peint des feuilles
GRIS_GRILLE = 0x59606E

LARGEURS = {
    "motorway": 16, "trunk": 14, "primary": 12, "secondary": 10, "tertiary": 8.5,
    "residential": 6.5, "unclassified": 6, "living_street": 5, "service": 4,
    "pedestrian": 5, "footway": 2.4, "cycleway": 2.2, "path": 1.6, "steps": 2.6,
    "track": 3, "bridleway": 2, "unknown": 4,
}
# Styles de façade (bits), lus par le shader toon.
STYLE_FENETRES = 1
STYLE_COMMERCE = 2
STYLE_EGLISE = 4
STYLE_LUCARNES = 16
STYLE_ARDOISE = 32
STYLE_ROUTE = 64
STYLE_PAVES = 128

# Familles de bâtiments (dessin des façades dans le shader).
TUFFEAU_CLASSIQUE = 0
COLOMBAGES = 1
BRIQUE = 2
MODERNE = 3
MONUMENTAL = 4
CREPI = 5
MOELLON = 6
BARRE = 7

BRIQUES = [0xB5523B, 0xC7694A, 0xA84A36, 0xBF6B4F]
TORCHIS = [0xF0E2C0, 0xEAD7A8, 0xF2E8D2, 0xE9CFA0]
MODERNES = [0xE9EBEE, 0xD9DDE3, 0xF0EDE6, 0xC9D2DC, 0xE6E1D6]
CREPIS = [0xF2DAD2, 0xF2E6BF, 0xDDE4EA, 0xE6EDD8, 0xEADCEA, 0xF3D6B8, 0xD8E6E4, 0xF5EBC9]
TUILES = [0xB4553F, 0xA94A35, 0xC0664A]
ZINC = [0x8C96A3, 0x7F8996]
TERRASSE = 0xA7ADB5
MOELLONS = [0x8A7F7A, 0x7C7478, 0x968B80, 0x857A6E, 0x9A9088]

PIETONS = {"pedestrian", "footway", "path", "steps", "bridleway", "cycleway", "living_street"}


def h32(texte):
    return zlib.crc32(texte.encode())


def choix(liste, graine):
    return liste[graine % len(liste)]


def vers_local(geom):
    from shapely import transform

    def f(c):
        out = np.empty_like(c)
        out[:, 0] = (c[:, 0] - LON0) * MX
        out[:, 1] = -(c[:, 1] - LAT0) * MZ
        return out

    return transform(geom, f)


ZONE = vers_local(box(OUEST, SUD, EST, NORD))


def polygones(geom):
    if geom is None or geom.is_empty:
        return []
    if isinstance(geom, Polygon):
        return [geom]
    if isinstance(geom, MultiPolygon):
        return list(geom.geoms)
    if hasattr(geom, "geoms"):
        res = []
        for g in geom.geoms:
            res += polygones(g)
        return res
    return []


def nuance(couleur, graine):
    """Décale légèrement la teinte et la clarté pour que deux voisins ne soient jamais identiques."""
    r, g, b = (couleur >> 16) & 255, (couleur >> 8) & 255, couleur & 255
    k = 0.93 + ((graine >> 4) % 13) / 100.0
    chaud = ((graine >> 9) % 9) - 4
    r = max(0, min(255, int(r * k + chaud * 1.5)))
    g = max(0, min(255, int(g * k)))
    b = max(0, min(255, int(b * k - chaud * 2.0)))
    return (r << 16) | (g << 8) | b


def r2(v):
    return round(float(v), 2)


def anneaux_et_triangles(poly):
    """Renvoie (anneaux plats [x,z,...], indices de triangles) pour un polygone avec trous."""
    poly = poly.buffer(0)
    if poly.is_empty or not isinstance(poly, Polygon):
        return None
    anneaux = []
    tous = []
    fins = []
    for anneau in [poly.exterior] + list(poly.interiors):
        pts = list(anneau.coords)[:-1]
        if len(pts) < 3:
            continue
        # Extérieur dans le sens horaire vu du dessus (X est, Z sud), trous dans l'autre sens.
        aire = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
        exterieur = len(anneaux) == 0
        if (aire > 0) != exterieur:
            pts.reverse()
        anneaux.append([r2(c) for p in pts for c in p])
        tous += pts
        fins.append(len(tous))
    if not anneaux:
        return None
    verts = np.array(tous, dtype=np.float64).reshape(-1, 2)
    tris = earcut.triangulate_float64(verts, np.array(fins, dtype=np.uint32))
    if len(tris) == 0:
        return None
    return anneaux, [int(i) for i in tris]


class Sortie:
    def __init__(self):
        self.prismes = []
        self.toits = []
        self.fleches = []
        self.arbres = []
        self.reperes = []
        self.objets = {}
        self.cheminees = []
        self.vegetation = []
        self.lignes = {"tram": [], "pieton": [], "route": []}
        self.interieurs = []
        self.cathedrale = None
        self.chateau = None
        self.portes_chateau = None
        self.dans_chateau = []
        self.hauteur_chateau = 0.0

    def objet(self, type_, x, z, angle=0.0):
        self.objets.setdefault(type_, []).append([r2(x), r2(z), round(float(angle), 2)])

    def prisme(self, type_, couleur, y0, y1, poly, simplifier=0.15, style=0, famille=0):
        for p in polygones(poly):
            if simplifier:
                p = p.simplify(simplifier, preserve_topology=True)
            if p.area < 0.5:
                continue
            res = anneaux_et_triangles(p)
            if res:
                self.prismes.append([type_, couleur, r2(y0), r2(y1), res[0], res[1], style, famille])


def lire(dossier, nom):
    with open(f"{dossier}/{nom}.json") as f:
        return json.load(f)


def nom_de(x):
    return (x.get("names") or {}).get("primary") or ""


def hauteur_batiment(b, aire, graine):
    if b.get("height"):
        return float(b["height"])
    if b.get("num_floors"):
        return float(b["num_floors"]) * 3.2 + 1.0
    cls = b.get("class") or ""
    if cls in ("shed", "garage", "garages", "roof", "carport", "hut"):
        return 3.0
    if cls == "house":
        return 7.5 + (graine % 3)
    if aire < 25:
        return 4.0
    return 10.0 + (graine % 7)


def toit_a_quatre_pans(sortie, poly, h, couleur):
    rect = poly.minimum_rotated_rectangle
    if not isinstance(rect, Polygon) or rect.area <= 0:
        return False
    pts = list(rect.exterior.coords)[:4]
    largeur = min(math.dist(pts[0], pts[1]), math.dist(pts[1], pts[2]))
    hauteur_toit = min(max(largeur * 0.38, 1.5), 6.0)
    sortie.toits.append([couleur, r2(h), r2(hauteur_toit), [r2(c) for p in pts for c in p]])
    return True


def tours_eglise(sortie, poly, corps, h_tour, h_fleche, deux_tours, graine):
    rect = poly.minimum_rotated_rectangle
    pts = list(rect.exterior.coords)[:4]
    a, b, c, d = [np.array(p) for p in pts]
    if np.linalg.norm(b - a) < np.linalg.norm(c - b):
        a, b, c, d = b, c, d, a
    # a-b est le grand axe ; les extrémités sont (d,a) et (b,c).
    bout1 = (a + d) / 2
    bout2 = (b + c) / 2
    ouest, est = (bout1, bout2) if bout1[0] < bout2[0] else (bout2, bout1)
    axe = (est - ouest) / np.linalg.norm(est - ouest)
    lat = np.array([-axe[1], axe[0]])
    largeur = min(np.linalg.norm(b - c), 30)
    cote = max(5.0, min(9.0, largeur * 0.32))
    centre = ouest + axe * (cote * 0.6)
    positions = [centre + lat * (largeur / 2 - cote * 0.55), centre - lat * (largeur / 2 - cote * 0.55)] if deux_tours else [centre]
    if deux_tours:
        sortie.facade = (float(ouest[0]), float(ouest[1]), float(-axe[0]), float(-axe[1]))
    for p in positions:
        carre = Polygon([
            p + axe * cote / 2 + lat * cote / 2, p + axe * cote / 2 - lat * cote / 2,
            p - axe * cote / 2 - lat * cote / 2, p - axe * cote / 2 + lat * cote / 2,
        ])
        sortie.prisme("b", PIERRE_EGLISE, 0, h_tour, carre, simplifier=0)
        sortie.fleches.append([choix(ARDOISE, graine), r2(p[0]), r2(p[1]), r2(h_tour), r2(cote * 0.62), r2(h_fleche), 8])


def construire(dossier):
    s = Sortie()
    eau_total = []
    ponts = []
    occupe = []

    # --- Eau -----------------------------------------------------------------
    for w in lire(dossier, "water"):
        g = swkt.loads(w["wkt"])
        if g.geom_type not in ("Polygon", "MultiPolygon"):
            continue
        g = vers_local(g).intersection(ZONE)
        if g.is_empty:
            continue
        eau_total.append(g)

    # --- Ponts ---------------------------------------------------------------
    infra = lire(dossier, "infra")
    for i in infra:
        if i["subtype"] == "bridge" and i["class"] == "bridge":
            g = vers_local(swkt.loads(i["wkt"]))
            if g.geom_type in ("Polygon", "MultiPolygon"):
                ponts.append(g.intersection(ZONE))

    # --- Routes --------------------------------------------------------------
    routes, pietons, trams = [], [], []
    lignes_brutes = {"tram": [], "pieton": [], "route": []}
    axes_routes = []
    toutes_routes = []
    tunnels = []
    for r in lire(dossier, "segments"):
        ligne = vers_local(swkt.loads(r["wkt"]))
        if ligne.geom_type != "LineString" or not ligne.intersects(ZONE):
            continue
        morceaux = [(0.0, 1.0, False)]
        drapeaux = r.get("road_flags") or r.get("rail_flags") or []
        coupes = []
        for d in drapeaux:
            entre = d.get("between") or [0.0, 1.0]
            if "is_tunnel" in d.get("values", []) or "is_underground" in d.get("values", []):
                coupes.append(("tunnel", entre))
            if "is_bridge" in d.get("values", []):
                coupes.append(("pont", entre))
        longueur = ligne.length
        if r["subtype"] == "rail":
            if r["class"] != "tram":
                continue
            largeur = 1.6
        else:
            largeur = LARGEURS.get(r.get("class") or "unknown", 4)
        for w in r.get("width_rules") or []:
            if w.get("value") and not w.get("between"):
                largeur = max(1.5, min(float(w["value"]), 20))
        pieces = [ligne]
        for type_, (a0, a1) in coupes:
            morceau = substring(ligne, a0 * longueur, a1 * longueur)
            if type_ == "pont" and morceau.length > 0:
                ponts.append(morceau.buffer(largeur / 2 + 0.6, cap_style="flat"))
            if type_ == "tunnel":
                tunnels.append(morceau)
                nouvelles = []
                for p in pieces:
                    reste = p.difference(morceau.buffer(0.05))
                    nouvelles += [g for g in getattr(reste, "geoms", [reste]) if g.length > 0]
                pieces = nouvelles
        for p in pieces:
            zone = p.buffer(largeur / 2, cap_style="round", quad_segs=3)
            cls_r = r.get("class") or ""
            if r["subtype"] == "rail":
                lignes_brutes["tram"].append(p)
            elif cls_r in ("footway", "pedestrian", "path", "living_street"):
                lignes_brutes["pieton"].append(p)
            elif cls_r in ("primary", "secondary", "tertiary", "residential", "unclassified", "trunk"):
                lignes_brutes["route"].append(p)
                if largeur >= 8:
                    axes_routes.append((p, largeur))
            if r["subtype"] != "rail":
                toutes_routes.append((p, largeur, cls_r))
            if r["subtype"] == "rail":
                trams.append(zone)
            elif (r.get("class") or "") in PIETONS:
                pietons.append(zone)
            else:
                routes.append(zone)

    # --- Sols : parcs, places, pelouses ---------------------------------------
    pelouses, places = [], []
    for u in lire(dossier, "land_use"):
        g = vers_local(swkt.loads(u["wkt"]))
        if g.geom_type not in ("Polygon", "MultiPolygon"):
            continue
        sub, cls = u["subtype"], u["class"]
        if sub in ("park",) or cls in ("grass", "garden", "flowerbed", "park", "playground", "orchard"):
            pelouses.append(g)
        elif sub == "pedestrian" or cls in ("plaza", "pedestrian", "schoolyard"):
            places.append(g)
    for l in lire(dossier, "land"):
        g = vers_local(swkt.loads(l["wkt"]))
        if g.geom_type in ("Polygon", "MultiPolygon") and l["subtype"] in ("grass", "forest", "shrub"):
            pelouses.append(g)

    def sol(liste, couleur, y, type_="s", style=0):
        if not liste:
            return None
        u = unary_union([g.buffer(0) for g in liste]).intersection(ZONE)
        s.prisme(type_, couleur, y, y, u, simplifier=0.3, style=style)
        return u

    pelouse_u = sol(pelouses, 0x86C95E, Y_PELOUSE)
    place_u = sol(places, 0xE4D9C6, Y_PLACE, style=STYLE_PAVES)
    eau_u = unary_union(eau_total) if eau_total else None
    if eau_u is not None:
        s.prisme("e", 0x4FA6DC, Y_EAU, Y_EAU, eau_u, simplifier=0.3)
    routes_u = sol(routes, 0x707688, Y_ROUTE, style=STYLE_ROUTE)
    sol(pietons, 0xD9CDB8, Y_PIETON, style=STYLE_PAVES)
    # Marquages au sol : pointillés au milieu des grandes rues.
    tirets = []
    for ligne, largeur in axes_routes:
        d = 0.0
        while d + 3.0 < ligne.length:
            tirets.append(substring(ligne, d, d + 3.0).buffer(0.08, cap_style="flat"))
            d += 7.0
    if tirets:
        s.prisme("s", 0xF4F1E8, Y_ROUTE + 0.015, Y_ROUTE + 0.015, unary_union(tirets).intersection(ZONE), simplifier=0.02)
    sol(trams, 0x8A8F9C, Y_TRAM)
    ponts_u = unary_union([p for p in ponts if not p.is_empty]).intersection(ZONE) if ponts else None
    if ponts_u is not None and eau_u is not None:
        tablier = ponts_u.intersection(eau_u.buffer(4))
        s.prisme("b", 0xD8CCB4, -1.2, Y_PONT, tablier, simplifier=0.2)
        # Parapets : bords des ponts au-dessus de l'eau.
        for p in polygones(tablier):
            bord = p.exterior.intersection(eau_u.buffer(-0.8))
            for seg in getattr(bord, "geoms", [bord]):
                if seg.length > 1:
                    s.prisme("b", 0xCFC2A8, 0.0, 1.1, seg.buffer(0.25, cap_style="flat"), simplifier=0.1)

    # --- Bâtiments -----------------------------------------------------------
    batiments = lire(dossier, "buildings")
    parties = lire(dossier, "parts")
    parties_par_bat = {}
    for p in parties:
        parties_par_bat.setdefault(p["building_id"], []).append(p)

    from shapely import STRtree as _Arbre

    commerces = [l.buffer(LARGEURS.get(c, 4) / 2) for l, w, c in toutes_routes
                 if c in ("pedestrian", "primary", "secondary", "tertiary", "living_street")]
    index_commerces = _Arbre(commerces if commerces else [Point(1e9, 1e9)])

    def cheminee(poly, y, graine):
        if (graine % 3) == 0 or poly.area < 30:
            return
        p = poly.representative_point()
        c = poly.centroid
        x = c.x + (p.x - c.x) * 0.5 + ((graine >> 6) % 5 - 2) * 0.6
        z = c.y + (p.y - c.y) * 0.5 + ((graine >> 9) % 5 - 2) * 0.6
        if poly.buffer(-0.6).contains(Point(x, z)):
            s.cheminees.append([r2(x), r2(z), r2(y), round(((graine >> 12) % 628) / 100, 2)])

    vieux_centres = []
    for b in batiments:
        n = nom_de(b)
        if b.get("class") == "cathedral":
            vieux_centres.append((vers_local(swkt.loads(b["wkt"])).centroid, 230.0))
        elif n.startswith("Église de la Trinité"):
            vieux_centres.append((vers_local(swkt.loads(b["wkt"])).centroid, 200.0))
    pietonnes = [l.buffer(LARGEURS.get(c, 4) / 2) for l, w, c in toutes_routes if c in ("pedestrian", "living_street")]
    index_pietons = _Arbre(pietonnes if pietonnes else [Point(1e9, 1e9)])
    terrasses = []

    def ajouter_batiment(b, poly, est_partie=False):
        graine = h32(b["id"])
        nom = nom_de(b)
        cls = b.get("class") or ""
        aire = poly.area
        h = hauteur_batiment(b, aire, graine)
        y0 = float(b.get("min_height") or 0.0) if est_partie else 0.0
        if h <= y0 + 0.5:
            return
        rid = ((b.get("sources") or [{}])[0].get("record_id") or "") if not est_partie else ""
        if rid.startswith("r6370230"):
            # Murailles et tours du château d'Angers : schiste et tuffeau en bandes.
            # La porte du château : on perce la muraille là où la voie d'accès la traverse,
            # en gardant le mur au-dessus du passage.
            passages = []
            for ligne in tunnels:
                if ligne.length > 0 and ligne.intersects(poly) and ligne.intersection(poly).length > 4:
                    passages.append(ligne.buffer(2.3, cap_style="square"))
            if passages:
                trou = unary_union(passages)
                s.prisme("b", SCHISTE, 0, h, poly.difference(trou), simplifier=0.1)
                s.prisme("b", SCHISTE, 5.2, h, poly.intersection(trou.buffer(0.02)), simplifier=0.1)
                s.portes_chateau = [r2(trou.centroid.x), r2(trou.centroid.y)]
            else:
                s.prisme("b", SCHISTE, 0, h, poly, simplifier=0.1)
            # Parapet continu des deux côtés du chemin de ronde, pour qu'on puisse y marcher sans tomber.
            parapet = poly.difference(poly.buffer(-0.45, join_style="mitre"))
            s.prisme("b", SCHISTE, h, h + 1.35, parapet, simplifier=0.1)
            s.hauteur_chateau = h
            s.reperes.append(["Château d'Angers", r2(poly.centroid.x), r2(poly.centroid.y), r2(h + 6)])
            s.chateau = poly
            return
        if cls in ("cathedral", "church", "chapel") or nom.startswith("Église") or nom.startswith("Cathédrale") or nom.startswith("Tour Saint"):
            if nom.startswith("Tour Saint"):
                s.prisme("b", PIERRE_EGLISE, 0, h * 0.72, poly, simplifier=0.1)
                c = poly.centroid
                s.fleches.append([choix(ARDOISE, graine), r2(c.x), r2(c.y), r2(h * 0.72), r2(math.sqrt(aire) * 0.62), r2(h), 8])
                s.reperes.append([nom, r2(c.x), r2(c.y), r2(h + 5)])
                return
            if h > 30:
                cathedrale = cls == "cathedral"
                if cathedrale:
                    s.cathedrale = poly
                corps = 26.0 if cathedrale else min(h * 0.45, 20.0)
                s.prisme("b", PIERRE_EGLISE, 0, corps, poly, simplifier=0.1, style=STYLE_EGLISE)
                toit_a_quatre_pans(s, poly, corps, choix(ARDOISE, graine))
                tours_eglise(s, poly, corps, h * 0.66 if cathedrale else h * 0.62, h, cathedrale, graine)
                if nom:
                    c = poly.centroid
                    s.reperes.append([nom, r2(c.x), r2(c.y), r2(h + 6)])
                return
            s.prisme("b", PIERRE_EGLISE, 0, h, poly, simplifier=0.1, style=STYLE_EGLISE)
            toit_a_quatre_pans(s, poly, h, choix(ARDOISE, graine))
            return
        c = poly.centroid
        vieille_ville = any(c.distance(v) < r for v, r in vieux_centres)
        tirage = (graine >> 7) % 100
        civique = cls in ("civic", "public", "government", "entertainment", "townhall", "museum", "university") or (nom and aire > 400)
        moderne = cls in ("commercial", "office", "retail", "parking", "school", "college", "hospital", "industrial", "supermarket") or (aire > 900 and not civique)
        if civique and h >= 8:
            famille = MONUMENTAL
        elif moderne and not vieille_ville:
            famille = MODERNE
        elif vieille_ville and aire < 260 and h < 15 and tirage < 45:
            famille = COLOMBAGES
        elif not vieille_ville and tirage < 14:
            famille = BRIQUE
        elif tirage > 80:
            famille = CREPI
        elif tirage > (58 if vieille_ville else 70) and h < 16 and aire < 500:
            famille = MOELLON
        else:
            famille = TUFFEAU_CLASSIQUE
        if h < 5 and famille == BRIQUE:
            famille = CREPI
        couleur = {
            COLOMBAGES: choix(TORCHIS, graine >> 3), BRIQUE: choix(BRIQUES, graine >> 3),
            MODERNE: choix(MODERNES, graine >> 3), MONUMENTAL: choix([0xEDE4D0, 0xF2EBDD, 0xE6DCC6], graine >> 3),
            CREPI: choix(CREPIS, graine >> 3), MOELLON: choix(MOELLONS, graine >> 3),
        }.get(famille, choix(TUFFEAU, graine >> 3))
        couleur = nuance(couleur, graine)
        style = STYLE_FENETRES if h >= 3.4 else 0
        if style and len(index_commerces.query(poly.buffer(4.0), predicate="intersects")) and (graine % 10) < 7:
            style |= STYLE_COMMERCE
            if len(index_pietons.query(poly.buffer(5.0), predicate="intersects")):
                terrasses.append(poly)
        ardoise = choix(ARDOISE, graine >> 5)
        if famille == BRIQUE and (graine % 2) == 0:
            ardoise = choix(TUILES, graine >> 5)
        if famille == MODERNE:
            # Toit plat : terrasse grise avec un édicule technique.
            s.prisme("b", couleur, y0, h, poly, style=style, famille=famille)
            s.prisme("b", TERRASSE, h, h + 0.5, poly.buffer(-0.4, join_style="mitre"), style=0)
            ed = poly.buffer(-max(2.0, math.sqrt(aire) * 0.3), join_style="mitre")
            if not ed.is_empty and ed.area > 8:
                p0 = ed.representative_point()
                s.prisme("b", choix(ZINC, graine), h + 0.5, h + 2.6, Point(p0.x, p0.y).buffer(1.6, cap_style="square"), style=0)
            return
        if famille == MONUMENTAL and aire > 150:
            murs = h - 2.0
            s.prisme("b", couleur, y0, murs, poly, style=style, famille=famille)
            corniche = poly.buffer(0.35, join_style="mitre")
            s.prisme("b", 0xDDD2BC, murs, murs + 0.6, corniche, simplifier=0.1)
            comble = poly.buffer(-1.2, join_style="mitre").simplify(0.2)
            if not comble.is_empty and comble.area > aire * 0.25:
                s.prisme("b", choix(ZINC + ARDOISE, graine), murs + 0.6, h + 1.0, comble, style=STYLE_LUCARNES | STYLE_ARDOISE)
            return
        if cls in ("shed", "garage", "garages", "roof", "carport", "hut") or aire < 20:
            s.prisme("b", couleur, y0, h, poly)
            return
        rect = poly.minimum_rotated_rectangle
        rectangularite = aire / rect.area if rect.area > 0 else 0
        if not poly.interiors and rectangularite > 0.9 and aire < 450:
            s.prisme("b", couleur, y0, h, poly, style=style, famille=famille)
            toit_a_quatre_pans(s, poly, h, ardoise)
            cheminee(poly, h + 0.5, graine)
            return
        if h > 6 and aire > 40:
            # Le couronnement change d'un immeuble à l'autre.
            sorte = (graine >> 10) % 10
            h_comble = 2.2 + ((graine >> 14) % 9) * 0.2
            retrait = 0.7 + ((graine >> 17) % 4) * 0.25
            style_comble = STYLE_LUCARNES | STYLE_ARDOISE
            if sorte in (6, 7):
                h_comble, style_comble = 1.7, STYLE_ARDOISE
            elif sorte == 8:
                ardoise = choix(ZINC, graine)
            murs = max(h - h_comble, y0 + 2.5)
            s.prisme("b", couleur, y0, murs, poly, style=style, famille=famille)
            if sorte == 9 and aire > 80:
                # Étage en attique, en retrait derrière une terrasse, sous un toit de zinc.
                attique = poly.buffer(-1.7, join_style="mitre").simplify(0.2)
                if not attique.is_empty and attique.area > aire * 0.25:
                    s.prisme("b", nuance(couleur, graine >> 2), murs, murs + 2.9, attique, style=STYLE_FENETRES, famille=famille)
                    s.prisme("b", choix(ZINC, graine), murs + 2.9, murs + 3.3, attique.buffer(0.3, join_style="mitre"), style=0)
                return
            comble = poly.buffer(-retrait, join_style="mitre").simplify(0.2)
            if not comble.is_empty and comble.area > aire * 0.25:
                s.prisme("b", ardoise, murs, h, comble, style=style_comble)
                cheminee(comble, h, graine)
            return
        s.prisme("b", couleur, y0, h, poly, style=style, famille=famille)

    # Les données contiennent des bâtiments en double (plusieurs sources) qui se
    # chevauchent : on garde d'abord ceux d'OpenStreetMap, puis on rogne ou on
    # écarte les suivants pour que deux murs ne soient jamais superposés.
    def priorite(b):
        jeu = ((b.get("sources") or [{}])[0].get("dataset") or "")
        return 0 if "OpenStreetMap" in jeu else 1

    candidats = []
    for b in sorted(batiments, key=priorite):
        if b.get("is_underground"):
            continue
        g = vers_local(swkt.loads(b["wkt"])).intersection(ZONE).buffer(0)
        if not g.is_empty:
            candidats.append((b, g))
    index_candidats = _Arbre([g for b, g in candidats])
    retenus = {}
    doublons = 0
    for no, (b, poly) in enumerate(candidats):
        gene = [retenus[k] for k in index_candidats.query(poly, predicate="intersects") if k in retenus and retenus[k].area < 4000]
        if gene:
            deja = unary_union(gene)
            commun = poly.intersection(deja).area
            if commun > 0.5 * poly.area:
                doublons += 1
                continue
            if commun > 0.5:
                poly = poly.difference(deja.buffer(0.05)).buffer(0)
                if poly.is_empty or poly.area < 8:
                    doublons += 1
                    continue
        retenus[no] = poly
    print("doublons écartés", doublons)
    for no, poly in retenus.items():
        b = candidats[no][0]
        for morceau_b in polygones(poly):
            s.dans_chateau.append((nom_de(b), morceau_b))
        mes_parties = parties_par_bat.get(b["id"], [])
        if mes_parties:
            union = unary_union([vers_local(swkt.loads(p["wkt"])).buffer(0) for p in mes_parties])
            if union.intersection(poly).area > 0.7 * poly.area and not (b.get("class") == "cathedral"):
                for p in mes_parties:
                    pp = vers_local(swkt.loads(p["wkt"])).intersection(ZONE)
                    for q in polygones(pp):
                        ajouter_batiment(p, q, est_partie=True)
                occupe.append(poly)
                continue
        for q in polygones(poly):
            ajouter_batiment(b, q)
        occupe.append(poly)

    occupe_u = unary_union([o.buffer(0) for o in occupe])

    # --- Intérieurs visitables : portes posées sur les bâtiments de la cour du château ---
    if s.chateau is not None:
        cour = s.chateau.convex_hull
        centre = cour.centroid
        choisis = []
        for nom, poly in s.dans_chateau:
            if poly.equals(s.chateau) or not cour.contains(poly.centroid) or poly.intersection(s.chateau).area > 0.3 * poly.area:
                continue
            if nom.startswith("Galerie de l'Apocalypse"):
                choisis.append(("apocalypse", "Galerie de l'Apocalypse", poly))
            elif poly.area > 800 and not nom:
                choisis.append(("chapelle", "Chapelle Sainte-Geneviève", poly))
        libre = occupe_u.buffer(0.3)

        def portes_possibles(poly):
            trouvees = []
            bord = poly.exterior
            for k in range(0, int(bord.length), 2):
                p = bord.interpolate(k)
                q = bord.interpolate(k + 0.5)
                tx, tz = q.x - p.x, q.y - p.y
                norme = math.hypot(tx, tz) or 1.0
                for sens in (1, -1):
                    nx, nz = sens * tz / norme, -sens * tx / norme
                    dehors = Point(p.x + nx * 2.5, p.y + nz * 2.5)
                    if libre.contains(dehors) or not cour.contains(dehors) or poly.contains(Point(p.x + nx * 0.5, p.y + nz * 0.5)):
                        continue
                    trouvees.append((dehors.distance(centre), p.x, p.y, nx, nz))
            return sorted(trouvees)

        for ident, nom, poly in choisis:
            # La porte est sur le mur le plus proche du centre de la cour, côté dégagé.
            possibles = portes_possibles(poly)
            if not possibles:
                continue
            m0 = possibles[0]
            s.interieurs.append({"id": ident, "nom": nom, "x": r2(m0[1]), "z": r2(m0[2]), "nx": r2(m0[3]), "nz": r2(m0[4])})
            if ident == "chapelle":
                # Le Logis royal occupe le même corps de bâtiment : sa porte est plus loin sur la façade.
                for m1 in possibles:
                    if math.hypot(m1[1] - m0[1], m1[2] - m0[2]) > 13:
                        s.interieurs.append({"id": "logis", "nom": "Logis royal", "x": r2(m1[1]), "z": r2(m1[2]), "nx": r2(m1[3]), "nz": r2(m1[4])})
                        break
        # Escalier du chemin de ronde : une porte au pied de la muraille, près de l'entrée du château.
        if s.portes_chateau:
            entree = Point(s.portes_chateau)
            dessus = s.chateau.buffer(-1.6)
            points = [g.exterior.interpolate(k) for g in polygones(dessus) for k in range(0, int(g.exterior.length), 2)]
            points = [p for p in points if 9 < p.distance(entree) < 60]
            points.sort(key=lambda p: p.distance(entree))
            for haut in points:
                dx, dz = centre.x - haut.x, centre.y - haut.y
                norme = math.hypot(dx, dz) or 1.0
                dx, dz = dx / norme, dz / norme
                pied = None
                for k in range(2, 60):
                    q = Point(haut.x + dx * k * 0.5, haut.y + dz * k * 0.5)
                    if not s.chateau.buffer(0.2).contains(q):
                        if not libre.contains(Point(q.x + dx * 2.5, q.y + dz * 2.5)) and not libre.contains(Point(q.x + dx * 1.0, q.y + dz * 1.0)):
                            pied = q
                        break
                descente = [p for p in points if 3.5 < p.distance(haut) < 9]
                if pied is not None and descente:
                    d0 = min(descente, key=lambda p: p.distance(haut))
                    s.interieurs.append({"id": "ronde", "nom": "Chemin de ronde", "x": r2(pied.x), "z": r2(pied.y), "nx": r2(dx), "nz": r2(dz),
                                         "haut": [r2(haut.x), r2(s.hauteur_chateau), r2(haut.y)], "descente": [r2(d0.x), r2(d0.y)]})
                    break

    # --- Cathédrale : porte au milieu de la façade ouest, sur le parvis ---
    if s.cathedrale is not None:
        poly = s.cathedrale
        libre_c = occupe_u.buffer(0.3)
        meilleur = None
        if getattr(s, "facade", None):
            fx, fz, nx, nz = s.facade
            p = poly.exterior.interpolate(poly.exterior.project(Point(fx, fz)))
            # Une galerie d'entrée précède la façade : on avance jusqu'au premier endroit dégagé.
            for k in range(0, 300):
                qx, qz = p.x + nx * k * 0.05, p.y + nz * k * 0.05
                if not occupe_u.contains(Point(qx - nx * 0.04, qz - nz * 0.04)) and not libre_c.contains(Point(qx + nx * 0.8, qz + nz * 0.8)) and not libre_c.contains(Point(qx + nx * 3.0, qz + nz * 3.0)):
                    meilleur = (0, qx, qz, nx, nz)
                    # La galerie d'entrée prend la pierre et le décor de la cathédrale.
                    derriere = Point(qx - nx * 1.0, qz - nz * 1.0)
                    for pr in s.prismes:
                        if pr[0] == "b" and pr[6] == 0 and len(pr[4][0]) >= 6:
                            if Polygon(list(zip(pr[4][0][0::2], pr[4][0][1::2]))).contains(derriere):
                                pr[1] = PIERRE_EGLISE
                                pr[6] = STYLE_EGLISE
                    break
        if meilleur:
            s.interieurs.append({"id": "cathedrale", "nom": "Cathédrale Saint-Maurice", "x": r2(meilleur[1]), "z": r2(meilleur[2]),
                                 "nx": r2(meilleur[3]), "nz": r2(meilleur[4]), "grand": 1})

    # --- Trottoirs dallés et bordures le long des chaussées --------------------
    if routes_u is not None:
        gene = [occupe_u.buffer(0.05)]
        if eau_u is not None:
            gene.append(eau_u)
        if pelouse_u is not None:
            gene.append(pelouse_u)
        gene_u = unary_union(gene)
        trottoir = routes_u.buffer(2.4, quad_segs=2).difference(routes_u).difference(gene_u)
        s.prisme("s", 0xCBC6BC, Y_ROUTE + 0.015, Y_ROUTE + 0.015, trottoir, simplifier=0.25, style=STYLE_PAVES)
        bordure = routes_u.buffer(0.22, quad_segs=2).difference(routes_u).difference(gene_u)
        s.prisme("s", 0xF0ECE2, Y_ROUTE + 0.025, Y_ROUTE + 0.025, bordure, simplifier=0.08)

    # --- Côté de chaque mur : 0 rue, 1 pignon (contre un voisin), 2 cour -------
    from shapely import STRtree as _ArbreC
    emprises = [g for o in occupe for g in polygones(o.buffer(0))]
    index_emprises = _ArbreC(emprises)
    lignes_cotes = [l for l, w, c in toutes_routes]
    index_cotes = _ArbreC(lignes_cotes)
    for pr in s.prismes:
        if pr[0] != "b" or not (pr[6] & STYLE_FENETRES):
            continue
        propre = Polygon([(pr[4][0][i], pr[4][0][i + 1]) for i in range(0, len(pr[4][0]), 2)]).buffer(0)
        cotes = []
        for anneau in pr[4]:
            n = len(anneau) // 2
            for i in range(n):
                ax, az = anneau[2 * i], anneau[2 * i + 1]
                bx, bz = anneau[2 * ((i + 1) % n)], anneau[2 * ((i + 1) % n) + 1]
                dx, dz = bx - ax, bz - az
                L = math.hypot(dx, dz)
                if L < 0.5:
                    cotes.append(1)
                    continue
                nx, nz = dz / L, -dx / L
                contre = 0
                for t in (0.25, 0.5, 0.75):
                    q = Point(ax + dx * t + nx * 1.3, az + dz * t + nz * 1.3)
                    for k in index_emprises.query(q, predicate="intersects"):
                        if emprises[k].intersection(propre).area < 0.5 * min(emprises[k].area, propre.area):
                            contre += 1
                            break
                if contre >= 2:
                    cotes.append(1)
                    continue
                q = Point(ax + dx * 0.5 + nx * 2.0, az + dz * 0.5 + nz * 2.0)
                k = index_cotes.nearest(q)
                cotes.append(0 if lignes_cotes[k].distance(q) < 20.0 else 2)
        pr.append(cotes)

    # --- Murs, haies, grilles ------------------------------------------------
    for i in infra:
        if i["subtype"] != "barrier":
            continue
        cls = i["class"]
        g = vers_local(swkt.loads(i["wkt"]))
        if g.geom_type not in ("LineString", "MultiLineString") or not g.intersects(ZONE):
            continue
        hauteur = i.get("height")
        if cls == "city_wall":
            prof, h, couleur = 1.6, hauteur or 8.0, SCHISTE
        elif cls == "wall":
            prof, h, couleur = 0.35, hauteur or 2.0, 0xE6DCC8
        elif cls == "retaining_wall":
            prof, h, couleur = 0.5, hauteur or 1.2, 0xD5CAB4
        elif cls == "fence":
            prof, h, couleur = 0.12, hauteur or 1.4, GRIS_GRILLE
        elif cls == "hedge":
            prof, h, couleur = 0.8, hauteur or 1.5, VERT_HAIE
        else:
            continue
        h = max(float(h), 0.5)
        zone = g.buffer(prof / 2, cap_style="flat", join_style="mitre").intersection(ZONE)
        if eau_u is not None:
            zone = zone.difference(eau_u.buffer(-1.0))
        s.prisme("b", couleur, 0, h, zone, simplifier=0.05)

    # --- Arbres --------------------------------------------------------------
    points = []
    for l in lire(dossier, "land"):
        if l["subtype"] != "tree":
            continue
        g = vers_local(swkt.loads(l["wkt"]))
        if l["class"] == "tree" and g.geom_type == "Point":
            points.append((g.x, g.y, h32(l["id"])))
        elif l["class"] == "tree_row" and g.geom_type == "LineString":
            n = max(1, int(g.length / 7))
            for k in range(n + 1):
                p = g.interpolate(k / n, normalized=True)
                points.append((p.x, p.y, h32(l["id"]) + k))
    from shapely import STRtree

    arbre_index = STRtree(polygones(occupe_u) + polygones(eau_u) if eau_u is not None else polygones(occupe_u))
    for x, z, graine in points:
        p = Point(x, z)
        if not ZONE.contains(p):
            continue
        if len(arbre_index.query(p.buffer(0.8), predicate="intersects")):
            continue
        s.arbres.append([r2(x), r2(z), round(0.8 + (graine % 50) / 100, 2), graine % 4])

    # --- Bloqueurs invisibles : eau (sauf ponts) et bord de la carte -----------
    if eau_u is not None:
        bloque = eau_u.buffer(-0.3)
        if ponts_u is not None:
            bloque = bloque.difference(ponts_u)
        s.prisme("x", 0, -1, 3, bloque, simplifier=0.3)
    minx, minz, maxx, maxz = ZONE.bounds
    for bord in (box(minx - 2, minz - 2, minx, maxz + 2), box(maxx, minz - 2, maxx + 2, maxz + 2),
                 box(minx - 2, minz - 2, maxx + 2, minz), box(minx - 2, maxz, maxx + 2, maxz + 2)):
        s.prisme("x", 0, -1, 60, bord, simplifier=0)

    # --- Repères -------------------------------------------------------------
    for u in lire(dossier, "land_use"):
        if nom_de(u) == "Place du Ralliement" and u["class"] == "plaza":
            c = vers_local(swkt.loads(u["wkt"])).centroid
            s.reperes.append(["Place du Ralliement", r2(c.x), r2(c.y), 8.0])
            depart = [r2(c.x), r2(c.y)]
    for b in batiments:
        if nom_de(b) in ("Grand Théâtre",):
            c = vers_local(swkt.loads(b["wkt"])).centroid
            s.reperes.append([nom_de(b), r2(c.x), r2(c.y), 36.0])
    for i in infra:
        if nom_de(i) in ("Pont de Verdun", "Pont de la Basse Chaîne") and i["wkt"].startswith("POLYGON"):
            c = vers_local(swkt.loads(i["wkt"])).centroid
            s.reperes.append([nom_de(i), r2(c.x), r2(c.y), 6.0])
    if eau_u is not None:
        riviere = max(polygones(eau_u), key=lambda p: p.area)
        c = riviere.representative_point()
        s.reperes.append(["La Maine", r2(c.x), r2(c.y), 4.0])

    # --- Mobilier urbain (points OpenStreetMap) ----------------------------
    from shapely import STRtree as _Arbre2
    lignes_routes = [l for l, w, c in toutes_routes]
    index_routes = _Arbre2(lignes_routes) if lignes_routes else None

    def orientation(pt):
        if index_routes is None:
            return 0.0, None
        i = index_routes.nearest(pt)
        ligne = lignes_routes[i]
        d = ligne.project(pt)
        a = ligne.interpolate(max(d - 1, 0))
        b = ligne.interpolate(min(d + 1, ligne.length))
        return math.atan2(b.y - a.y, b.x - a.x), i

    TYPES = {
        ("transportation", "street_lamp"): "lampadaire", ("pedestrian", "bench"): "banc",
        ("waste_management", "waste_basket"): "poubelle", ("transit", "bicycle_parking"): "arceau",
        ("emergency", "fire_hydrant"): "borne_incendie", ("barrier", "bollard"): "potelet",
        ("transportation", "traffic_signals"): "feu", ("transit", "bus_stop"): "abribus",
        ("power", "catenary_mast"): "poteau_tram", ("pedestrian", "artwork"): "statue",
        ("water", "drinking_water"): "fontaine", ("pedestrian", "post_box"): "boite_lettres",
    }
    zebras = []
    for i in infra:
        g = vers_local(swkt.loads(i["wkt"]))
        if g.geom_type != "Point" or not ZONE.contains(g):
            continue
        cle = (i["subtype"], i["class"])
        if cle == ("transportation", "crossing"):
            angle, k = orientation(g)
            if k is None:
                continue
            ligne, largeur, cls = toutes_routes[k]
            if cls in PIETONS or largeur < 5 or ligne.distance(g) > 2:
                continue
            ca, sa = math.cos(angle), math.sin(angle)
            for n in range(int(largeur / 1.0)):
                off = -largeur / 2 + 0.5 + n * 1.0
                cx, cz = g.x - sa * off, g.y + ca * off
                zebras.append(Polygon([
                    (cx + ca * 1.3 - sa * 0.25, cz + sa * 1.3 + ca * 0.25),
                    (cx - ca * 1.3 - sa * 0.25, cz - sa * 1.3 + ca * 0.25),
                    (cx - ca * 1.3 + sa * 0.25, cz - sa * 1.3 - ca * 0.25),
                    (cx + ca * 1.3 + sa * 0.25, cz + sa * 1.3 - ca * 0.25)]))
            continue
        if cle in TYPES:
            if occupe_u.contains(g):
                continue
            angle, _ = orientation(g)
            s.objet(TYPES[cle], g.x, g.y, angle)
    if zebras:
        s.prisme("s", 0xF4F1E8, Y_ROUTE + 0.02, Y_ROUTE + 0.02, unary_union(zebras).intersection(ZONE), simplifier=0.0)

    # --- Terrasses de café devant les commerces des rues piétonnes ----------
    pietons_lignes = [l for l, w, c in toutes_routes if c in ("pedestrian", "living_street")]
    vus = []
    for poly in terrasses:
        if len(s.objets.get("terrasse", [])) >= 140:
            break
        bord = poly.exterior
        for l in pietons_lignes:
            if l.distance(poly) > 9:
                continue
            p_rue = l.interpolate(l.project(poly.centroid))
            p_mur = bord.interpolate(bord.project(p_rue))
            dx, dz = p_rue.x - p_mur.x, p_rue.y - p_mur.y
            d = math.hypot(dx, dz)
            if d < 2.5:
                continue
            x, z = p_mur.x + dx / d * 2.4, p_mur.y + dz / d * 2.4
            pt = Point(x, z)
            if occupe_u.contains(pt) or any(pt.distance(v) < 9 for v in vus):
                continue
            vus.append(pt)
            s.objet("terrasse", x, z, math.atan2(dz, dx))
            break

    # --- Commerces visitables : une porte sur six commerces des rues piétonnes ---
    # Les enseignes et les intérieurs sont inventés (aucun plan ni nom de commerce réel).
    ENSEIGNES = [("boulangerie", "Boulangerie Au Bon Pain d'Anjou"), ("librairie", "Librairie La Plume d'Anjou"),
                 ("cafe", "Café Le Petit Angevin"), ("fleuriste", "Fleuriste Aux Fleurs de Loire"),
                 ("epicerie", "Épicerie du Roi René"), ("boutique", "Boutique Atelier Maine")]
    ralliement = Point(315, -75)
    portes_c = []
    for poly in sorted(terrasses, key=lambda q: q.centroid.distance(ralliement)):
        if len(portes_c) >= len(ENSEIGNES):
            break
        if poly.area < 60 or any(poly.centroid.distance(Point(q[0], q[1])) < 55 for q in portes_c):
            continue
        bord = poly.exterior
        for l in pietons_lignes:
            if l.distance(poly) > 7:
                continue
            p_rue = l.interpolate(l.project(poly.centroid))
            p_mur = bord.interpolate(bord.project(p_rue))
            dx, dz = p_rue.x - p_mur.x, p_rue.y - p_mur.y
            d = math.hypot(dx, dz)
            if d < 2.0:
                continue
            nx, nz = dx / d, dz / d
            # Le mur doit être droit autour de la porte, et la rue dégagée devant.
            k0 = bord.project(p_mur)
            voisins = [bord.interpolate(k0 + e) for e in (-1.6, 1.6)]
            if any(abs((v.x - p_mur.x) * nx + (v.y - p_mur.y) * nz) > 0.08 for v in voisins):
                continue
            if not poly.contains(Point(p_mur.x - nx * 0.6, p_mur.y - nz * 0.6)):
                continue
            if any(occupe_u.buffer(0.3).contains(Point(p_mur.x + nx * k, p_mur.y + nz * k)) for k in (0.8, 1.6, 3.2, 5.0, 7.5)):
                continue
            devant = Point(p_mur.x + nx * 1.8, p_mur.y + nz * 1.8)
            if any(devant.distance(v) < 3.6 for v in vus):
                continue
            portes_c.append((p_mur.x, p_mur.y, nx, nz))
            break
    for k, (x, z, nx, nz) in enumerate(portes_c):
        s.interieurs.append({"id": "commerce_%d" % k, "nom": ENSEIGNES[k][1], "type": ENSEIGNES[k][0],
                             "x": r2(x), "z": r2(z), "nx": r2(nx), "nz": r2(nz)})

    # --- Voitures garées sur les places de stationnement OSM ----------------
    for i in infra:
        if (i["subtype"], i["class"]) != ("transit", "parking_space"):
            continue
        g = vers_local(swkt.loads(i["wkt"]))
        if g.geom_type != "Polygon" or not ZONE.contains(g.centroid) or occupe_u.contains(g.centroid):
            continue
        if g.area < 8 or g.area > 40 or (h32(i["id"]) % 100) < 25:
            continue
        rect = g.minimum_rotated_rectangle
        pts = list(rect.exterior.coords)
        a, b = pts[0], pts[1]
        if math.dist(pts[1], pts[2]) > math.dist(a, b):
            a, b = pts[1], pts[2]
        s.objet("voiture_garee", g.centroid.x, g.centroid.y, math.atan2(b[1] - a[1], b[0] - a[0]))

    # --- Buissons et fleurs dans les parcs ----------------------------------
    import random
    alea = random.Random(49000)
    if pelouse_u is not None:
        libre = pelouse_u.difference(occupe_u)
        minx2, minz2, maxx2, maxz2 = libre.bounds
        essais = 0
        index_libre = _Arbre2(polygones(libre))
        while len(s.vegetation) < 5000 and essais < 120000:
            essais += 1
            x = alea.uniform(minx2, maxx2)
            z = alea.uniform(minz2, maxz2)
            pt = Point(x, z)
            if len(index_libre.query(pt, predicate="within")) == 0:
                continue
            s.vegetation.append([r2(x), r2(z), round(alea.uniform(0.6, 1.4), 2), alea.randrange(6)])

    # --- Lignes pour le tram, les voitures et les passants -------------------
    from shapely.ops import linemerge
    for cle, lignes in lignes_brutes.items():
        if not lignes:
            continue
        fusion = linemerge(unary_union(lignes))
        for l in getattr(fusion, "geoms", [fusion]):
            l = l.intersection(ZONE)
            for m in getattr(l, "geoms", [l]):
                if m.geom_type == "LineString" and m.length > (60 if cle != "pieton" else 40):
                    m = m.simplify(0.4)
                    s.lignes[cle].append([r2(c) for pt in m.coords for c in pt])

    minx, minz, maxx, maxz = ZONE.bounds
    return {
        "version": 1,
        "source": "© contributeurs OpenStreetMap (ODbL), via Overture Maps",
        "origine": [LON0, LAT0],
        "limites": [r2(minx), r2(minz), r2(maxx), r2(maxz)],
        "depart": depart,
        "prismes": s.prismes,
        "toits": s.toits,
        "fleches": s.fleches,
        "arbres": s.arbres,
        "reperes": s.reperes,
        "objets": s.objets,
        "cheminees": s.cheminees,
        "vegetation": s.vegetation,
        "lignes": s.lignes,
        "interieurs": s.interieurs,
        "porte_chateau": s.portes_chateau,
    }


def main():
    dossier = sys.argv[1] if len(sys.argv) > 1 else "brut"
    sortie = sys.argv[2] if len(sys.argv) > 2 else "donnees/angers_centre.json"
    data = construire(dossier)
    with open(sortie, "w") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print({k: len(v) for k, v in data["objets"].items()}, "cheminees", len(data["cheminees"]),
          "vegetation", len(data["vegetation"]), {k: len(v) for k, v in data["lignes"].items()})
    print("prismes", len(data["prismes"]), "toits", len(data["toits"]), "fleches", len(data["fleches"]),
          "arbres", len(data["arbres"]), "reperes", [r[0] for r in data["reperes"]])


if __name__ == "__main__":
    main()
