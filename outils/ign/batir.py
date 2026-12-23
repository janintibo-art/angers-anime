"""Monte un bâtiment d'après ce que l'IGN en sait : ses volumes, ses étages, ses murs, son époque et son vrai toit.

Le centre (refaire_centre.py) et les quartiers du sud (fabriquer_sud.py) s'en servent tous les deux. Le « chantier »
qu'on donne à `Batisseur.batir` reçoit les pièces : `s` (construire_ville.Sortie), `toitures`, et deux fonctions,
`murs(no, forme, couleur, y0, y1, style, famille, sans_dessus)` et `silhouette(forme, h, toit, couleur, couleur_toit)`.
`no` est le rang du volume dans l'index du chantier, ou None pour une remise, dont tous les murs sont aveugles.

Un toit : [couleur, couleur du mur, y, nombre de coins, [x, z, hauteur…], triangles des pans, triangles des pignons,
graine, matière]. Matières : 0 ardoise, 1 tuile, 2 zinc ou tôle, 3 verre.
"""
import json
import math
import os
import sys

import mapbox_earcut as earcut
import numpy as np
from compas_cgal import straight_skeleton_2 as squelette
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.affinity import rotate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import split
from shapely.strtree import STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import construire_ville as cv  # noqa: E402
from releve import MANSARDE, PANS, PLAT, Corps, Releve, polygones  # noqa: E402

r2 = cv.r2
choix = cv.choix

# Époques, dans la famille d'un mur : famille + 8 * époque. toon.gdshaderinc change les fenêtres, les portes et la corniche.
ANCIEN, ENTRE_DEUX, APRES_GUERRE, RECENT = 0, 1, 2, 3
HANGAR = cv.MODERNE                    # un mur « moderne » d'époque ANCIEN est un hangar bardé de tôle
ARDOISE, TUILE, ZINC, VERRE = 0, 1, 2, 3
STYLE_SERRE = 60
BETONS = [0xEFE9DC, 0xE6E2DA, 0xF3EDE2, 0xE9DFCF, 0xDDE1E2, 0xF1E4D2]
ENDUITS = [0xF3EBDC, 0xEFE4CF, 0xF6F1E6, 0xEAD9BE, 0xF1DFC8, 0xEDE6DA, 0xE8DCC8, 0xF4E9D2]     # pavillons et résidences
TOLES = [0xD5DADF, 0xB9C3CC, 0xE3E2DC, 0x9FB2BF, 0xC9CBBF, 0xA9B8A8, 0xD9C9B4]                # hangars
ARDOISES = [0x465270, 0x515E7C, 0x5C6A88, 0x697794, 0x77849F]
ARDOISES_LICHEN = [0x555766, 0x626472, 0x6F717D, 0x7C7D86, 0x8A8A8F]
BOIS = [0xB98F68, 0xA87F5C, 0x9A7B60, 0xC09C78]
ANNEXES = {"shed", "garage", "garages", "roof", "carport", "hut", "allotment_house", "toilets", "service", "transformer_tower"}
ACTIVITES = {"commercial", "office", "retail", "parking", "school", "college", "hospital", "industrial", "supermarket", "warehouse",
             "kindergarten", "sports_centre", "sports_hall", "stadium", "hotel", "university"}
CIVILS = {"civic", "public", "government", "entertainment", "townhall", "museum", "university"}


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


def toiture(poly, y0, pente, graine, pignons, haut_max=5.2, debord=0.22):
    """Toit à pans exacts (squelette droit) : [y0, nombre de coins, [x, z, hauteur...], triangles, triangles de pignon].

    Avec des pignons, les bouts triangulaires des ailes sont redressés en murs."""
    if poly.interiors:
        return None
    large = poly.simplify(0.3).buffer(debord, join_style="mitre", mitre_limit=2.0)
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
            if len(face) == 3 and len(voisins[s]) == 3 and 3.0 < l < 16.0 and not any(s in faces[q] for q in droits):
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


def couper(poly, angle, centre):
    """Les morceaux du contour de part et d'autre d'une droite."""
    r = math.hypot(poly.bounds[2] - poly.bounds[0], poly.bounds[3] - poly.bounds[1]) + 5
    ca, sa = math.cos(angle), math.sin(angle)
    ligne = LineString([(centre.x - ca * r, centre.y - sa * r), (centre.x + ca * r, centre.y + sa * r)])
    return [p for p in polygones(split(poly, ligne)) if p.area > 0.5]


def pieces_de_toit(poly, profondeur=0):
    """Un toit se calcule sur un contour simple : une cour intérieure ou une forme compliquée se coupe en deux, puis encore."""
    simple = poly.simplify(0.35)
    if profondeur > 4 or (not simple.interiors and len(simple.exterior.coords) < 24):
        return [poly]
    angle = math.radians(Releve.directions(poly)[0])
    if simple.interiors:
        c = Polygon(max(simple.interiors, key=lambda a: Polygon(a).area)).centroid
        essais = [couper(poly, a, c) for a in (angle, angle + math.pi / 2)]
        morceaux = max(essais, key=lambda m: min((p.area for p in m), default=0) if len(m) > 1 else -1)
    else:
        pts = np.asarray(poly.exterior.coords)
        long = max((angle, angle + math.pi / 2), key=lambda a: np.ptp(pts[:, 0] * math.cos(a) + pts[:, 1] * math.sin(a)))
        morceaux = couper(poly, long + math.pi / 2, poly.centroid)
    if len(morceaux) < 2:
        return [poly]
    return [q for m in morceaux for q in pieces_de_toit(m, profondeur + 1)]


def toits_du_volume(poly, y0, faite, graine, pignons, debord=0.22):
    """Les toits d'un volume dont le faîte est à `faite` mètres au-dessus des murs, ou None si sa forme s'y refuse."""
    pieces = pieces_de_toit(poly)
    res = []
    for p in pieces:
        t = toiture(p, y0, 2.3, graine, pignons or len(pieces) > 1, haut_max=faite, debord=debord)
        if t is None:
            return None
        res.append(t)
    return res


# --- Teintes ---------------------------------------------------------------------------------------

def eclaircir(teinte):
    """La couleur d'un toit vue d'avion, ramenée à la clarté du jeu : un peu plus claire et plus franche."""
    t = np.asarray(teinte, float)
    m = max(float(t.mean()), 1.0)
    c = 255.0 * (m / 255.0) ** 0.62 + (t - m) * 1.35
    r, g, b = (int(min(max(round(v / 6.0) * 6, 0), 250)) for v in c)
    return (r << 16) | (g << 8) | b


def toit_vu(fiche, teinte, plat, graine, tole=False):
    """(couleur, matière) du toit, d'après la photo aérienne et le matériau que donne la fiche."""
    code = (fiche or {}).get("materiaux_de_la_toiture") or "00"
    t = teinte if teinte is not None and float(np.mean(teinte)) > 20 else None
    rouge = float(t[0] - t[2]) if t is not None else 0.0
    clair = float(np.mean(t)) if t is not None else 122.0
    if plat:
        return (eclaircir(t) if t is not None else cv.TERRASSE), ZINC
    if rouge > 24 or (code[0] == "1" and rouge > 3) or (t is None and code[0] == "1"):
        return cv.nuance(choix(cv.TUILES, graine >> 5), graine), TUILE
    if tole or code[0] == "3" or (clair > 178 and code[0] != "2"):
        return (eclaircir(t) if tole and t is not None else choix(cv.ZINC, graine >> 5)), ZINC
    # Les ardoises, de la plus sombre à la plus claire ; les vieilles tirent vers le gris chaud du lichen.
    k = int(np.clip((clair - 84) / 20, 0, 4)) if t is not None else (graine >> 5) % 5
    k = min(max(k + (graine >> 7) % 3 - 1, 0), 4)
    return (ARDOISES_LICHEN if rouge > -7 and graine % 3 else ARDOISES)[k], ARDOISE


# --- De quel côté regarde un mur -------------------------------------------------------------------------

class Voisinage:
    """Tous les volumes d'un quartier, leurs hauteurs, et l'axe des rues : de quoi dire ce qu'il y a devant un mur."""

    def __init__(self, formes, hauteurs, rues):
        self.index = STRtree(formes)
        self.hauteurs = hauteurs
        self.rues = STRtree(rues or [LineString([(1e9, 1e9), (1e9, 1e9 + 1)])])

    def cote(self, a, b, propre, y1):
        """0 : sur la rue, 1 : contre un voisin, 2 : côté cour. `propre` : le rang de son volume, `y1` : la hauteur du mur."""
        dx, dz = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dz)
        if l < 0.5:
            return 1
        nx, nz = dz / l, -dx / l
        contre = 0
        for t in (0.25, 0.5, 0.75):
            q = Point(a[0] + dx * t + nx * 1.0, a[1] + dz * t + nz * 1.0)
            # Une remise adossée au mur n'en bouche pas les fenêtres : il faut un voisin assez haut.
            contre += any(k != propre and self.hauteurs[k] > 0.55 * y1 for k in self.index.query(q, predicate="intersects"))
        if contre >= 2:
            return 1
        m = Point(a[0] + dx * 0.5 + nx * 0.6, a[1] + dz * 0.5 + nz * 0.6)
        k = self.rues.query_nearest(m, max_distance=22.0)
        if len(k) == 0:
            return 2
        axe = self.rues.geometries[k[0]]
        q = axe.interpolate(axe.project(m))
        if (q.x - m.x) * nx + (q.y - m.y) * nz < 0.1 * m.distance(q):
            return 2                                     # la rue la plus proche est derrière, ou de profil
        return 0 if len(self.index.query(LineString([m, q]), predicate="crosses")) == 0 else 2

    def habiller(self, prismes, no, y1):
        """Ajoute à des murs le côté de chacun ; ceux d'une remise (`no` vaut None) sont tous aveugles."""
        for p in prismes:
            p.append([1 if no is None else self.cote(a, b, no, y1)
                      for anneau in p[4] for pts in (list(zip(anneau[0::2], anneau[1::2])),) for a, b in zip(pts, pts[1:] + pts[:1])])


# --- Le bâtiment --------------------------------------------------------------------------------------

class Batisseur:
    def __init__(self, dossier):
        self.r = Releve(dossier)
        dates = [(f["g"].centroid.x, f["g"].centroid.y, int(f["date_d_apparition"][:4])) for f in self.r.fiches
                 if f.get("date_d_apparition") and f.get("usage_1") != "Annexe"]
        self.dates = np.array(dates, float)
        self.voisins = cKDTree(self.dates[:, :2])

    def annee(self, poly, fiche):
        """L'année de construction ; à défaut, celle des voisins."""
        if fiche and fiche.get("date_d_apparition"):
            return int(fiche["date_d_apparition"][:4])
        c = poly.centroid
        d, k = self.voisins.query((c.x, c.y), k=5, distance_upper_bound=140.0)
        ans = [self.dates[i, 2] for i, e in zip(k, d) if math.isfinite(e)]
        return int(np.median(ans)) if ans else 1965

    # -- Existe-t-il, et quelle forme a-t-il ?
    def fantome(self, poly, fiche, d_osm, serre=False):
        """Vrai pour une emprise que le relevé laser ne voit pas et que l'IGN ne connaît pas : une ombre, un arbre pris pour un toit."""
        if fiche or serre:
            return False
        cel = self.r.cellules(poly, 0.2)
        if cel is None or len(cel[2]) < 4:
            return False
        h = float(np.percentile(cel[2], 80))
        return h < 1.2 or (not d_osm and h > 6.5 and poly.area < 90)

    def volumes(self, poly, fiche):
        """Les volumes du bâtiment, avec des hauteurs vraisemblables : un arbre penché sur un toit ne le relève pas."""
        egout = float(fiche["hauteur"]) if fiche and fiche.get("hauteur") else None
        toit = 0.0
        if fiche and fiche.get("altitude_maximale_toit") is not None and fiche.get("altitude_minimale_toit") is not None:
            toit = min(max(float(fiche["altitude_maximale_toit"]) - float(fiche["altitude_minimale_toit"]), 0.0), 9.0)
        petit = poly.area < 42
        res = []
        for c in self.r.corps(poly):
            total = c.h + c.faite
            if not c.sur or total < 1.7:
                # Rien au relevé : un bâtiment plus récent que le survol, une serre, un auvent.
                c.h, c.faite, c.toit = (egout or 2.6), toit if toit > 0.9 else 0.0, PANS if toit > 0.9 else PLAT
            elif egout is not None and total > egout + toit + 2.6 and poly.area < 220:
                c.h, c.faite, c.toit, c.pignons = egout, min(max(toit, 0.0), 4.5), PANS if toit > 0.9 else PLAT, True
            elif egout is None and petit and total > 4.4:
                c.h, c.faite, c.toit = 2.5, 0.0, PLAT
            c.h = max(c.h, 2.1)
            res.append(c)
        return res

    # -- De quoi a-t-il l'air ?
    def facade(self, poly, fiche, corps, classe, nom, graine, civil=False, bois=False):
        """(famille + 8 * époque, couleur, annexe, hangar) du bâtiment."""
        f = fiche or {}
        an = self.annee(poly, fiche)
        murs = f.get("materiaux_des_murs") or "00"
        usage = f.get("usage_1") or ""
        aire = poly.area
        h = max((c.h for c in corps), default=3.0)
        haut = max((c.h + c.faite for c in corps), default=3.0)
        logements = f.get("nombre_de_logements") or 0
        etages = f.get("nombre_d_etages") or 0
        tirage = (graine >> 7) % 100
        epoque = ANCIEN if an < 1915 else ENTRE_DEUX if an < 1949 else APRES_GUERRE if an < 1980 else RECENT
        leger = bool(f.get("construction_legere"))
        annexe = (classe in ANNEXES and h < 5) or (usage == "Annexe" and aire < 120 and h < 4.2) or (aire < 30 and h < 4.4) or (leger and aire < 60 and h < 4.4) or haut < 2.9
        if annexe:
            if epoque == ANCIEN and tirage < 45 and not leger:
                return cv.MOELLON, cv.nuance(choix(cv.MOELLONS, graine >> 3), graine), True, False
            return cv.CREPI + 8 * epoque, cv.nuance(choix((BOIS if leger and tirage < 60 else cv.CREPIS + ENDUITS), graine >> 3), graine), True, False
        activite = classe in ACTIVITES or usage in ("Industriel", "Commercial et services", "Agricole", "Sportif") and logements == 0
        if usage == "Commercial et services" and aire < 260 and epoque < APRES_GUERRE:
            activite = False                              # une boutique au pied d'une vieille maison
        nature = f.get("nature") or ""
        collectif = classe in ("apartments", "dormitory") or logements >= 5 or (etages >= 4 and aire > 180) or (h > 10.5 and aire > 220)
        if civil and h >= 7 and epoque < APRES_GUERRE:
            return cv.MONUMENTAL + 8 * epoque, cv.nuance(choix([0xEDE4D0, 0xF2EBDD, 0xE6DCC6], graine >> 3), graine), False, False
        if activite and epoque >= APRES_GUERRE and not logements:
            hangar = nature.startswith("Industriel") or usage in ("Industriel", "Agricole") or classe in ("industrial", "warehouse", "supermarket") or (aire > 700 and h < 9)
            if hangar and aire > 140:
                return HANGAR, cv.nuance(choix(TOLES, graine >> 3), graine), False, True
            return cv.MODERNE + 8 * epoque, cv.nuance(choix(cv.MODERNES, graine >> 3), graine), False, False
        if epoque >= APRES_GUERRE:
            if collectif and h > 7.0:
                return cv.BARRE + 8 * epoque, cv.nuance(choix(BETONS if epoque == APRES_GUERRE else BETONS + ENDUITS + [0xE9C9A6, 0xD9B59A], graine >> 3), graine), False, False
            if epoque == APRES_GUERRE and tirage < 7:
                return cv.MOELLON + 8 * epoque, cv.nuance(choix(cv.MOELLONS, graine >> 3), graine), False, False
            return cv.CREPI + 8 * epoque, cv.nuance(choix(ENDUITS, graine >> 3), graine), False, False
        # Avant la guerre : le tuffeau et le schiste d'Anjou, un peu de brique, les pans de bois là où il y en a vraiment.
        if bois or ("6" in murs and an <= 1720 and aire < 320 and h > 4.5):
            return cv.COLOMBAGES, cv.nuance(choix(cv.TORCHIS, graine >> 3), graine), False, False
        if "4" in murs and tirage < 70 or epoque == ENTRE_DEUX and tirage < 14:
            return cv.BRIQUE + 8 * epoque, cv.nuance(choix(cv.BRIQUES, graine >> 3), graine), False, False
        if usage == "Agricole" or (h < 4.6 and tirage < 34) or tirage < (10 if epoque == ANCIEN else 34):
            return cv.MOELLON + 8 * epoque, cv.nuance(choix(cv.MOELLONS, graine >> 3), graine), False, False
        if tirage > (84 if epoque == ANCIEN else 60) or "5" in murs:
            return cv.CREPI + 8 * epoque, cv.nuance(choix(cv.CREPIS + ENDUITS, graine >> 3), graine), False, False
        return cv.TUFFEAU_CLASSIQUE + 8 * epoque, cv.nuance(choix(cv.TUFFEAU, graine >> 3), graine), False, False

    # -- Le monter
    def batir(self, chantier, numeros, volumes, fiche, facade, graine, commerce=False, cheminees=True):
        """Pose tous les volumes d'un bâtiment. `numeros` : leurs rangs dans l'index du chantier, pour les murs mitoyens."""
        famille, couleur, annexe, hangar = facade
        s = chantier.s
        epoque = famille // 8
        for no, c in zip(numeros, volumes):
            poly, h = c.poly, c.h
            style = 0 if annexe else cv.STYLE_FENETRES
            basse = h + c.faite * 0.5 < 3.0
            if annexe:
                no = None                                    # aucun mur d'une remise n'a de fenêtre
                if famille % 8 == cv.MOELLON:
                    style = cv.STYLE_FENETRES                # c'est le shader qui y peint les moellons
            if commerce and not basse and not hangar and famille % 8 not in (cv.MODERNE, cv.BARRE):
                style |= cv.STYLE_COMMERCE
            teinte, matiere = toit_vu(fiche, c.teinte, c.toit == PLAT, graine, tole=hangar)
            if c.toit == MANSARDE and poly.area > 34:
                if self._mansarde(chantier, no, c, couleur, style, famille, graine, teinte, matiere, cheminees):
                    continue
            if c.toit != PLAT:
                toits = toits_du_volume(poly, h, max(c.faite, 0.5), graine, c.pignons)
                if toits:
                    chantier.murs(no, poly, couleur, 0, h, style, famille, True)
                    for t, haut in toits:
                        chantier.toitures.append([teinte, couleur] + t + [matiere])
                    if cheminees and epoque < RECENT and not hangar and poly.area > 40 and not basse:
                        self._cheminees(s, toits, epoque, graine)
                    chantier.silhouette(poly, h, c.faite, couleur, teinte)
                    continue
                # Une forme impossible à couvrir de pans : un comble en retrait.
                comble = poly.buffer(-min(1.4, 0.12 * math.sqrt(poly.area)), join_style="mitre").simplify(0.2)
                chantier.murs(no, poly, couleur, 0, h, style, famille, False)
                if not comble.is_empty and comble.area > 0.25 * poly.area:
                    s.prisme("b", teinte, h, h + max(c.faite * 0.6, 0.8), comble, style=cv.STYLE_ARDOISE)
                chantier.silhouette(poly, h, c.faite, couleur, teinte)
                continue
            self._terrasse(chantier, no, c, couleur, style, famille, teinte, graine)

    def _terrasse(self, chantier, no, c, couleur, style, famille, teinte, graine):
        """Un toit plat : l'acrotère, le gravier ou l'étanchéité à sa vraie teinte, et ce qui dépasse sur le toit."""
        s, poly, h = chantier.s, c.poly, c.h
        chantier.murs(no, poly, couleur, 0, h, style, famille, False)
        bord = 0.15 if poly.area < 45 else 0.4
        s.prisme("b", teinte, h, h + (0.12 if poly.area < 45 else 0.32), poly.buffer(-bord, join_style="mitre"))
        for forme, haut in c.edicules:
            s.prisme("b", choix(cv.ZINC + [0xD9D6CC], graine), h + 0.2, h + haut, forme, simplifier=0)
        chantier.silhouette(poly, h, 0.0, couleur, teinte)

    def _mansarde(self, chantier, no, c, couleur, style, famille, graine, teinte, matiere, cheminees):
        """Un comble à la Mansart : le brisis presque droit et ses lucarnes, puis le terrasson en pente douce."""
        s, poly, h = chantier.s, c.poly, c.h
        brisis = max(min(0.74 * c.faite, 5.5), 1.8)
        pied = poly.buffer(-0.2, join_style="mitre").simplify(0.15)
        if pied.geom_type != "Polygon" or pied.is_empty:
            return False
        x0, z0, x1, z1 = pied.bounds
        pente = min(0.85, min(x1 - x0, z1 - z0) * 0.14)            # la même règle que constructeur_ville.gd
        dessus = pied.buffer(-pente - 0.02, join_style="mitre")
        dessus = max(polygones(dessus), key=lambda q: q.area, default=None)
        if dessus is None or dessus.area < 0.3 * poly.area:
            return False
        toits = toits_du_volume(dessus, h + brisis, max(c.faite - brisis, 0.5), graine, False, debord=0.12)
        chantier.murs(no, poly, couleur, 0, h, style, famille, False)
        avant = len(s.prismes)
        s.prisme("b", teinte, h, h + brisis, pied, simplifier=0, style=cv.STYLE_LUCARNES | cv.STYLE_ARDOISE)
        if toits:
            for p in s.prismes[avant:]:
                p[5] = []
            for t, haut in toits:
                chantier.toitures.append([teinte, couleur] + t + [ZINC if graine % 3 == 0 else matiere])
            if cheminees:
                self._cheminees(s, toits, 0, graine)
        chantier.silhouette(poly, h + brisis, max(c.faite - brisis, 0.0), couleur, teinte)
        return True

    # -- Les serres
    def serre(self, chantier, poly, fiche, graine):
        """Une serre : des murs de verre et, sur les grandes, un faîte tous les 8 m environ."""
        egout = float(fiche["hauteur"]) if fiche and fiche.get("hauteur") else 3.0
        h = min(max(egout, 2.2), 6.0)
        s = chantier.s
        blanc = choix([0xD9ECE6, 0xDDEFEA, 0xD3E7E2, 0xE4F1EC], graine)
        angle = Releve.directions(poly)[0]
        droit = rotate(poly, -angle, origin=(0, 0))
        x0, z0, x1, z1 = droit.bounds
        if x1 - x0 < z1 - z0:
            angle += 90.0
            droit = rotate(poly, -angle, origin=(0, 0))
            x0, z0, x1, z1 = droit.bounds
        nefs = min(max(round((z1 - z0) / 8.0), 1), 40)
        pas = (z1 - z0) / nefs
        couvertes = []
        for k in range(nefs):
            for q in polygones(droit.intersection(box(x0 - 1, z0 + k * pas, x1 + 1, z0 + (k + 1) * pas))):
                if q.area > 6:
                    t = toiture(rotate(q, angle, origin=(0, 0)), h, 0.5, graine, True, haut_max=2.0, debord=0.0)
                    if t:
                        couvertes.append(t[0])
        avant = len(s.prismes)
        s.prisme("b", blanc, 0, h, poly, simplifier=0.1, style=STYLE_SERRE)
        if couvertes:
            for p in s.prismes[avant:]:
                p[5] = []
            for t in couvertes:
                chantier.toitures.append([blanc, blanc] + t + [VERRE])
        chantier.silhouette(poly, h, 1.2 if nefs == 1 else 0.0, blanc, 0xDDEFEA)

    # -- Les églises
    def clocher(self, poly):
        """La tour et sa flèche, lues dans le relevé : (x, z, côté, haut de la tour, pointe), ou None."""
        cel = self.r.cellules(poly, -1.0, brut=True)
        if cel is None or len(cel[2]) < 60:
            return None
        x, z, h, _ = cel
        i, j = np.round((x - x.min()) * 2).astype(int), np.round((z - z.min()) * 2).astype(int)
        grille = np.zeros((i.max() + 1, j.max() + 1), np.float32)
        grille[i, j] = h
        k = int(h.argmax())
        sommet, ici = float(h[k]), (i[k], j[k])
        aires, avant = [], None
        for niveau in np.arange(sommet - 1.0, 4.0, -1.0):
            rangs, _ = ndimage.label(grille > niveau, structure=np.ones((3, 3)))
            la = rangs == rangs[ici]
            aire = la.sum() * 0.25
            if aire > 150 or (avant is not None and aire > 1.9 * avant + 14):
                break
            aires.append((niveau, aire, la))
            avant = aire
        if len(aires) < 5:
            return None                                  # le faîte de la nef, pas une tour
        plein = float(np.median([a for _, a, _ in aires[len(aires) // 2:]]))
        haut_tour = max((n for n, a, _ in aires if a > 0.72 * plein), default=aires[-1][0])
        bas = aires[-1][2] if aires[-1][1] < 1.5 * plein else aires[len(aires) // 2][2]
        gi, gj = np.nonzero(bas)
        cote = min(max(math.sqrt(plein), 2.6), 11.0)
        return float(x.min() + gi.mean() / 2), float(z.min() + gj.mean() / 2), cote, haut_tour, sommet

    def eglise(self, chantier, poly, graine):
        """Nef, bas-côtés et chevet à leurs vraies hauteurs, en tuffeau, puis le clocher là où il est."""
        s = chantier.s
        ardoise = choix(ARDOISES, graine)
        for c in self.r.corps(poly):
            c.h = min(max(c.h, 2.6), 27.0)
            avant = len(s.prismes)
            s.prisme("b", cv.PIERRE_EGLISE, 0, c.h, c.poly, simplifier=0.1, style=cv.STYLE_EGLISE)
            toits = toits_du_volume(c.poly, c.h, min(max(c.faite, 1.0), 14.0), graine, c.pignons) if c.toit != PLAT else None
            if toits:
                for p in s.prismes[avant:]:
                    p[5] = []
                for t, _ in toits:
                    chantier.toitures.append([ardoise, cv.PIERRE_EGLISE] + t + [ARDOISE])
            elif c.toit != PLAT:
                cv.toit_a_quatre_pans(s, c.poly, c.h, ardoise)
            else:
                s.prisme("b", ardoise, c.h, c.h + 0.3, c.poly.buffer(-0.3, join_style="mitre"))
            chantier.silhouette(c.poly, c.h, c.faite, cv.PIERRE_EGLISE, ardoise)
        tour = self.clocher(poly)
        if tour is None:
            return None
        x, z, cote, haut, pointe = tour
        angle = math.radians(Releve.directions(poly)[0])
        ca, sa = math.cos(angle) * cote / 2, math.sin(angle) * cote / 2
        carre = Polygon([(x + ca - sa, z + sa + ca), (x - ca - sa, z - sa + ca), (x - ca + sa, z - sa - ca), (x + ca + sa, z + sa - ca)])
        s.prisme("b", cv.PIERRE_EGLISE, 0, haut, carre, simplifier=0, style=cv.STYLE_EGLISE if haut > 14 else 0)
        s.fleches.append([ardoise, r2(x), r2(z), r2(haut), r2(cote * 0.62), r2(max(pointe, haut + 1.2)), 8 if pointe - haut > 4 else 4])
        chantier.silhouette(carre, haut, max(pointe - haut, 1.0), cv.PIERRE_EGLISE, ardoise)
        return x, z, pointe

    @staticmethod
    def _cheminees(s, toits, epoque, graine):
        """Une souche au bout du faîte, là où est le mur mitoyen ; deux sur les vieilles maisons longues."""
        fiche, _ = max(toits, key=lambda t: t[1])
        y0, n, sommets = fiche[0], fiche[1], fiche[2]
        noeuds = [(sommets[3 * i], sommets[3 * i + 1], sommets[3 * i + 2]) for i in range(n, len(sommets) // 3)]
        if not noeuds:
            return
        haut = max(p[2] for p in noeuds)
        faite = [p for p in noeuds if p[2] > 0.9 * haut]
        if haut < 0.9 or graine % 8 == 0:
            return
        a = faite[(graine >> 4) % len(faite)]
        b = max(faite, key=lambda p: math.dist(p[:2], a[:2]))
        l = math.dist(a[:2], b[:2])
        for p, q in ((a, b), (b, a))[:2 if epoque == ANCIEN and l > 6 and graine % 5 < 3 else 1]:
            k = min(0.7 / l, 0.5) if l > 0.5 else 0.0
            angle = math.atan2(q[1] - p[1], q[0] - p[0]) if l > 0.5 else (graine % 628) / 100
            s.cheminees.append([r2(p[0] + (q[0] - p[0]) * k), r2(p[1] + (q[1] - p[1]) * k), r2(y0 + haut - 0.5), round(angle % math.tau, 2)])


def relire(chemin):
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


__all__ = ["Batisseur", "Voisinage", "Corps", "PLAT", "PANS", "MANSARDE", "toiture", "toits_du_volume", "toit_vu", "eclaircir"]
