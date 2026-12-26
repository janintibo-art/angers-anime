"""Pose la ville à plat sur le terrain : c'est le dernier outil avant le jeu.

Utilisation :  python3 poser_ville.py terrain.npz horizon.npz angers_centre.json sud.bin dossier_de_sortie
  terrain.npz : fabriquer_terrain.py ; horizon.npz : les altitudes lointaines (lire_ign.py, finesse 13)
Les données à plat ne sont jamais modifiées. Le dossier de sortie reçoit :
  relief.bin          la grille d'altitudes, le sol solide de toute la carte, les sols du centre et l'horizon
  angers_centre.json  le centre sans ses sols, chaque bâtiment avec le niveau de son rez-de-chaussée
  sud.bin             la même chose pour chaque carré du sud, avec ses sols et sa silhouette

L'ouest (v56) :  ANGERS_ZONE=ouest python3 poser_ville.py terrain.npz horizon.npz angers_centre.json ouest.bin dossier_de_sortie \\
                 --voisins=sud.bin
  ne pose que ses carrés et refait les silhouettes d'alentour : le dossier reçoit ouest.bin et relief.bin, avec les sols du centre
  (coudre_les_sols.py). Les voisins, à plat eux aussi, ne donnent que leurs eaux et leurs ponts.

Un prisme reçoit une valeur de plus, en dixième place :
  un nombre : le niveau du rez-de-chaussée, le même pour tout le bâtiment ;
  une liste : le sol sous chacun de ses coins (un mur, une haie, une grille suivent la pente).
"""
import json
import math
import os
import struct
import sys
import time
from multiprocessing import Pool

import numpy as np
import shapely
import zstandard
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
sys.path.insert(0, os.path.join(ICI, ".."))
import construire_ville as cv  # noqa: E402
import draper  # noqa: E402
import etendue  # noqa: E402
import monuments_ouest as demeures  # noqa: E402
import monuments_sud as monuments  # noqa: E402
import plat  # noqa: E402
import rtin  # noqa: E402
import toits  # noqa: E402

COTE = plat.COTE
BLOC = 160.0                  # les sols du sud sont rangés par quarts de carré, comme les bâtiments
MURAILLE = 0x6B5D63
CHATEAU = box(-420, -80, -200, 160)
NIVEAU_CHATEAU = 18.0         # pied des tours : le chemin de ronde est 30 m plus haut, 17 m au-dessus de la cour
EAU_LOIN = 0x4FA6DC            # la couleur des nappes d'eau dans les données (scripts/eau.gd, REPERE)
SCHISTE, ROCHE = 0x968B92, 40  # les falaises : leur teinte, et le style que toon.gdshader peint en blocs de schiste
PIERRE, TERRE = 0xCDC2AE, 0xA39274
NATURE = {0x86C95E, 0x9CCB74, 0xA6CB72, 0x98C763, 0xEEDDA8, 0xEADFC4, 0xA9C08C, 0xB4C795, 0x6FA850, 0xA9C06C, 0xC3BE7E, 0xB9CF74, 0xA2CE6C, 0x98C864, 0xC6CFAE, 0x86B858}
EN_PENTE = 256                # « famille » d'un pavage qui suit le relief : toon.gdshader dessine des marches là où il est raide
MOELLON = 1 + 256 * (6 + 8)   # mur de moellons aveugle, le même code que pour un pignon
# Les couches de sol se recouvrent, à deux centimètres près. Le terrain solide est au niveau des rues : on
# marche sur ce qu'on voit (à plat, les couches allaient de 0 à 21 cm et les pieds s'y enfonçaient).
BALLAST_GARE = 0xBDB1A2
PLAGE = 0xEADFC4
ROUTE = 64                    # le style des chaussées
BORDURE, PIERRES = 0xF0ECE2, 48   # la bordure de trottoir et son caniveau : leur teinte, et le style qui les peint
LECHE = 3.5                   # l'eau du lac continue d'autant sous le sable des plages : c'est la pente qui dessine le bord
PASSAGE = 0xF4F1E8            # les bandes des passages piétons, qui s'arrêtent au caniveau
PASSAGES = {0x707688, 0xD9CDB8, 0xCDB78C}    # chaussées, allées, chemins : ce qu'aucun parapet ne barre
ACIER, DESSOUS_D_ACIER = 0x5E7276, 0x3F4C50  # les ponts de fer
CANIVEAU = 0.34               # sa largeur, prise sur la chaussée
FINESSE_BORD = 4.0            # la distance au bord est écrite quatre fois plus grande, pour tenir dans les mêmes arrondis
DIRECTIONS = 128              # le demi-tour des bordures, en autant de directions
COUCHES = {0.0: -0.06, 0.02: -0.05, 0.04: -0.04, 0.05: -0.035, 0.08: -0.02}

r2 = lambda v: round(float(v), 2)


def couche(haut, couleur):
    """Hauteur d'une couche au-dessus du terrain, d'après celle qu'elle avait à plat."""
    if haut > 0.3 or couleur == BALLAST_GARE:
        return haut          # le liseré des quais de la gare, et le gravier sous ses rails
    return COUCHES.get(haut, haut - 0.12)


def lineaire(hexa, alpha=1.0):
    c = np.array([(hexa >> 16) & 255, (hexa >> 8) & 255, hexa & 255]) / 255.0
    return [*np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4), alpha]


# --- Paquets binaires ---------------------------------------------------------------------------------

def ecrire_paquet(chemin, tete, parts):
    """Une table en JSON, puis des morceaux compressés : {rubrique: {cle: octets}} → [début, taille, taille dépliée]."""
    presse = zstandard.ZstdCompressor(level=19)
    corps = bytearray()
    table = dict(tete)
    for rubrique, morceaux in parts.items():
        table[rubrique] = {}
        for cle, octets in morceaux.items():
            petit = octets if isinstance(octets, tuple) else (presse.compress(octets), len(octets))
            table[rubrique][cle] = [len(corps), len(petit[0]), petit[1]]
            corps += petit[0]
    t = json.dumps(table, ensure_ascii=False, separators=(",", ":")).encode()
    with open(chemin, "wb") as f:
        f.write(struct.pack("<I", len(t)) + t + corps)
    return {r: sum(v[1] for v in table[r].values()) for r in parts}


def presser(octets):
    return zstandard.ZstdCompressor(level=19).compress(octets), len(octets)


def en_json(d):
    return json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode()


class Nappe:
    """Des triangles colorés : lus d'un bloc par le jeu, sans une seule boucle."""

    def __init__(self):
        self.p, self.n, self.c, self.uv, self.uv2 = [], [], [], [], []

    def ajouter(self, p, n, c, uv2, uv=None):
        """p, n : (m, 3, 3) ; c : (m, 4) ; uv2 : (m, 2) ou (m, 3, 2) ; uv : (m, 3, 2)."""
        m = len(p)
        if not m:
            return
        # Godot montre la face dont les coins tournent dans le sens des aiguilles d'une montre.
        face = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        envers = (face * n.sum(1)).sum(1) > 0
        p, n = p.copy(), n.copy()
        p[envers], n[envers] = p[envers][:, [0, 2, 1]], n[envers][:, [0, 2, 1]]
        uv = np.zeros((m, 3, 2)) if uv is None else uv.copy()
        uv[envers] = uv[envers][:, [0, 2, 1]]
        uv2 = np.asarray(uv2, float)
        uv2 = np.repeat(uv2[:, None], 3, 1) if uv2.ndim == 2 else uv2.copy()
        uv2[envers] = uv2[envers][:, [0, 2, 1]]
        self.p.append(p.reshape(-1, 3))
        self.n.append(n.reshape(-1, 3))
        self.c.append(np.repeat(np.asarray(c, float), 3, 0))
        self.uv.append(uv.reshape(-1, 2))
        self.uv2.append(uv2.reshape(-1, 2))

    def octets(self, avec_uv):
        if not self.p:
            return struct.pack("<II", 0, 0)
        tout = np.concatenate([np.concatenate(v) for v in ((self.p, self.n, self.c, self.uv2, self.uv) if avec_uv else (self.p, self.n, self.c, self.uv2))], 1).astype(np.float32)
        u, inv = np.unique(tout, axis=0, return_inverse=True)
        # Les sommets dans l'ordre de leur premier usage : voisins en mémoire comme sur le terrain.
        inv = inv.reshape(-1)
        premier = np.full(len(u), len(inv))
        np.minimum.at(premier, inv, np.arange(len(inv)))
        ordre = np.argsort(premier)
        rang = np.empty(len(u), int)
        rang[ordre] = np.arange(len(u))
        u, inv = u[ordre], rang[inv]
        colonnes = [u[:, 0:3], u[:, 3:6], u[:, 6:10], u[:, 10:12]] + ([u[:, 12:14]] if avec_uv else [])
        return struct.pack("<II", len(u), len(inv)) + b"".join(np.ascontiguousarray(q).tobytes() for q in colonnes) + inv.astype(np.int32).tobytes()


# --- Sols -----------------------------------------------------------------------------------------------

def bords_de_rue(d, zone):
    """Le bord des chaussées d'un morceau de ville, en segments ; sans les coupures droites entre deux morceaux."""
    routes = unary_union([plat.polygone(p[4]) for p in d["prismes"] if p[0] == "s" and p[6] == ROUTE])
    x0, z0, x1, z1 = zone.bounds
    segments = []
    for g in plat.morceaux(routes):
        for r in [g.exterior, *g.interiors]:
            c = np.asarray(r.coords)
            segments.append(np.stack([c[:-1], c[1:]], 1))
    if not segments:
        return routes, None
    s = np.concatenate(segments)
    coupe = np.zeros(len(s), bool)
    for axe, v in ((0, x0), (0, x1), (1, z0), (1, z1)):
        coupe |= (np.abs(s[:, :, axe] - v) < 0.05).all(1)
    return routes, shapely.STRtree(shapely.linestrings(s[~coupe])) if (~coupe).any() else None


def caniveaux(couches, routes, zone):
    """Élargit la bordure de trottoir d'un caniveau pris sur la chaussée, et y arrête les passages piétons."""
    bordures = [c for c in couches if c[1] == BORDURE]
    if not bordures or routes.is_empty:
        return couches
    pierre = unary_union([c[0].buffer(0) for c in bordures])
    # Au-delà de la zone, la chaussée continue : pas de caniveau en travers de la rue à la coupure.
    suite = unary_union([routes, zone.buffer(3).difference(zone)])
    rigole = routes.difference(suite.buffer(-CANIVEAU, join_style="mitre", mitre_limit=2.0))
    rigole = rigole.intersection(pierre.buffer(CANIVEAU + 0.02, quad_segs=1)).simplify(0.02)
    tout = unary_union([pierre.buffer(0.004), rigole.buffer(0.004)]).buffer(-0.004)
    res = [c for c in couches if c[1] not in (BORDURE, PASSAGE)]
    res += [(q, BORDURE, bordures[0][2], PIERRES) for q in plat.morceaux(tout) if q.area > 0.02]
    shapely.prepare(rigole)
    for g, *reste in [c for c in couches if c[1] == PASSAGE]:
        res += [(q, *reste) for q in plat.morceaux(g.difference(rigole) if rigole.intersects(g) else g) if q.area > 0.02]
    return res


def nappes(T, couches, cases, bords=None, zone=None):
    """couches : [forme, couleur, hauteur au-dessus du sol, style]. Rend une nappe par case, où cases(x, z) nomme la case.

    bords : la chaussée et ses bords (bords_de_rue) ; les bordures de trottoir en reçoivent la distance, négative
    du côté de la chaussée, et la direction : le shader y peint la pierre, sa face et le caniveau.
    zone : le morceau de ville que l'on pose. Un triangle du terrain à cheval sur son bord y reste, où que soit son milieu ;
    sinon il manque un bout de sol (jusqu'à la v55, des trous de dix mètres tout autour du centre)."""
    res = {}
    if not couches:
        return res
    coins, f, k = draper.decouper(T, [c[0] for c in couches], [c[2] for c in couches])
    teinte = np.array([c[1] for c in couches])[f]
    haut = np.array([c[2] for c in couches])[f]
    style = np.array([c[3] for c in couches])[f].astype(float)
    x, z = coins[..., 0], coins[..., 1]
    y = np.round((T.y(x.ravel(), z.ravel()).reshape(-1, 3) + haut[:, None]) * 256) / 256
    n = np.round(T.normale(x.ravel(), z.ravel()) * 64).reshape(-1, 3, 3) / 64
    pente = T.pente[k]
    pietons = np.isin(teinte, list(plat.PIETON | plat.PAVE))
    style = np.where(pietons, 128 + EN_PENTE, style)
    raide = np.round(T.entre(x.ravel(), z.ravel(), T.raideur)[0].reshape(-1, 3) * 64) / 64 * pietons[:, None]
    # Un sol naturel trop raide est de la roche nue : le dessin des blocs et des fissures est dans le shader.
    roc = (np.isin(teinte, list(NATURE)) & (pente > 0.62)) | ((teinte == 0xC8C3BA) & (pente > 0.75))
    teinte = np.where(roc, SCHISTE, teinte)
    style = np.where(roc, ROCHE, style)
    b = np.flatnonzero(style == PIERRES)
    if len(b) and bords is not None and bords[1] is not None:
        pts = shapely.points(x[b].ravel(), z[b].ravel())
        loin = np.zeros(len(pts))
        (i, _), dist = bords[1].query_nearest(pts, return_distance=True, all_matches=False)
        loin[i] = dist
        shapely.prepare(bords[0])
        loin = np.where(shapely.contains(bords[0], pts), -loin, loin).reshape(-1, 3)
        raide[b] = np.round(np.clip(loin, -0.5, 0.5) * FINESSE_BORD * 64) / 64
        milieux = shapely.points(x[b].mean(1), z[b].mean(1))
        (i, qui), _ = bords[1].query_nearest(milieux, return_distance=True, all_matches=False)
        s = shapely.get_coordinates(bords[1].geometries[qui]).reshape(-1, 2, 2)
        vers = np.zeros(len(b))
        vers[i] = np.arctan2(s[:, 1, 1] - s[:, 0, 1], s[:, 1, 0] - s[:, 0, 0])
        style[b] = PIERRES + 256 * (np.round(vers / math.pi * DIRECTIONS).astype(int) % DIRECTIONS)
    couleurs = {int(t): lineaire(int(t)) for t in np.unique(teinte)}
    c = np.array([couleurs[int(t)] for t in teinte])
    p = np.stack([x, y, z], -1)
    # Une nappe par case, d'après le triangle du terrain qui la porte.
    m = T.coins[k][:, :3].mean(1)
    if zone is not None:
        coin, bout = np.array(zone.bounds).reshape(2, 2)
        m = np.clip(m, coin + 0.01, bout - 0.01)
    cle = cases(m[:, 0], m[:, 1])
    ordre = np.lexsort((k, f))
    uniques, no = np.unique(cle, axis=0, return_inverse=True)
    no = no.reshape(-1)
    for q in range(len(uniques)):
        i = ordre[no[ordre] == q]
        nappe = res.setdefault(tuple(int(v) for v in uniques[q]), Nappe())
        nappe.ajouter(p[i], n[i], c[i], np.stack([np.repeat(style[i][:, None], 3, 1), raide[i]], -1))
    return res


# --- L'eau, les quais, les ponts --------------------------------------------------------------------------

class Eau:
    """Toute l'eau de la carte : son niveau, ses rives, les ponts qui l'enjambent."""

    def __init__(self, T, eaux, tabliers, bords):
        self.T = T
        plans = plat.morceaux(unary_union([e.buffer(0.3) for e in eaux]).buffer(-0.3))
        self.plans = [p for p in plans if p.area > 1]
        niveaux = [(Point(e[0], e[1]), e[3]) for e in T.eaux]
        arbre = STRtree([p for p, _ in niveaux])
        self.niveaux = [niveaux[int(arbre.nearest(p))][1] if not any(p.buffer(1).contains(niveaux[i][0]) for i in arbre.query(p.buffer(1)))
                        else next(niveaux[i][1] for i in arbre.query(p.buffer(1)) if p.buffer(1).contains(niveaux[i][0])) for p in self.plans]
        self.arbre = STRtree(self.plans)
        # Un tablier livré en plusieurs pièces n'en fait plus qu'une.
        self.ponts = [p for p in plat.morceaux(unary_union([t.buffer(0.8, join_style="mitre") for t in tabliers]).buffer(-0.75, join_style="mitre")) if p.area > 3]
        self.dessous = unary_union(self.ponts) if self.ponts else Polygon()
        self.libre = [p.difference(self.dessous) if p.intersects(self.dessous) else p for p in self.plans]
        self.arbre_libre = STRtree(self.libre)
        self.bords = bords

    def niveau(self, g):
        i = self.arbre.query(g, predicate="intersects")
        if not len(i):
            return self.niveaux[int(self.arbre.nearest(g))]
        return self.niveaux[max(i, key=lambda k: self.plans[k].intersection(g).area)]

    def retirer(self, g):
        """La forme sans ce qui est au-dessus de l'eau ; et ce morceau-là, à part."""
        i = self.arbre_libre.query(g, predicate="intersects")
        if not len(i):
            return g, None
        e = unary_union([self.libre[k] for k in i])
        return g.difference(e), g.intersection(e)

    def rives(self):
        """Les murs de quai : [points le long de la rive, l'eau à droite]."""
        for p, n in zip(self.plans, self.niveaux):
            p = shapely.geometry.polygon.orient(p, 1.0)
            for anneau in [p.exterior, *p.interiors]:
                yield plier(self.T, np.asarray(anneau.coords)), n


def plier(T, pts, ecart=0.10):
    """La même ligne, avec un point de plus partout où le sol plie."""
    res = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        n = int(math.hypot(b[0] - a[0], b[1] - a[1]) / 2.5)
        if n >= 2:
            t = np.arange(n + 1) / n
            q = a + (b - a) * t[:, None]
            y = T.y(q[:, 0], q[:, 1])

            def couper(i, j):
                if j - i < 2:
                    return
                e = np.abs(y[i:j + 1] - np.linspace(y[i], y[j], j - i + 1))
                if e.max() > ecart:
                    k = i + int(np.argmax(e))
                    couper(i, k)
                    res.append(q[k])
                    couper(k, j)

            couper(0, n)
        res.append(b)
    return np.array(res)


def ouvrages(T, eau, cases, passages=(), plages=Polygon()):
    """Les murs de quai et de berge, la maçonnerie des ponts. Rend des nappes et des prismes (margelles, parapets).

    passages : les rues et les chemins ; ni margelle ni parapet ne les barre. plages : là, pas de talus au bord de l'eau."""
    res, prismes = {}, []
    ouverts = [q for q in (g.buffer(-0.35) for g in passages) if not q.is_empty]
    arbre_ouverts = STRtree(ouverts) if ouverts else None

    def dresser(sorte, piece, haut, teinte):
        k = arbre_ouverts.query(piece, predicate="intersects") if ouverts else []
        for q in plat.morceaux(piece.difference(unary_union([ouverts[i] for i in k])) if len(k) else piece):
            if q.area > (0.12 if len(k) else 0.0):
                prismes.append((sorte, q, 0.0, haut, teinte))

    def vers(p, n, teinte, uv, long, graine=0, moellon=True):
        """Un lot de quadrilatères verticaux : p (m, 4, 3) dans l'ordre bas, bas, haut, haut."""
        m = p.mean(1)
        cle = cases(m[:, 0], m[:, 2])
        code = MOELLON + 8192 * (graine % 500) if moellon else 0
        for c in np.unique(cle, axis=0):
            i = np.flatnonzero((cle == c).all(1))
            nappe = res.setdefault(tuple(int(v) for v in c), Nappe())
            for a, b, d in ((0, 1, 2), (0, 2, 3)):
                nappe.ajouter(p[i][:, [a, b, d]], np.repeat(n[i][:, None], 3, 1), np.tile(lineaire(teinte), (len(i), 1)),
                              np.tile([code, long], (len(i), 1)), uv[i][:, [a, b, d]])

    for pts, n in eau.rives():
        a, b = pts[:-1], pts[1:]
        d = b - a
        long = np.hypot(d[:, 0], d[:, 1])
        milieu = (a + b) / 2
        ok = (long > 0.02) & shapely.contains_xy(eau.bords, milieu[:, 0], milieu[:, 1])
        ya, yb = T.y(a[:, 0], a[:, 1]) - 0.02, T.y(b[:, 0], b[:, 1]) - 0.02
        haut = (ya + yb) / 2 - n
        ok &= haut > np.where(shapely.contains_xy(plages, milieu[:, 0], milieu[:, 1]), 0.8, 0.12)
        # L'anneau tourne dans le sens direct (x, z) : l'eau est à gauche, donc à (−dz, dx).
        nn = np.column_stack([-d[:, 1], np.zeros(len(d)), d[:, 0]]) / np.maximum(long, 1e-6)[:, None]
        u = np.concatenate([[0], np.cumsum(long)])
        bas = n - 0.4
        p = np.stack([np.column_stack([a[:, 0], np.full(len(a), bas), a[:, 1]]), np.column_stack([b[:, 0], np.full(len(a), bas), b[:, 1]]),
                      np.column_stack([b[:, 0], yb, b[:, 1]]), np.column_stack([a[:, 0], ya, a[:, 1]])], 1)
        uv = np.stack([np.column_stack([u[:-1], ya]), np.column_stack([u[1:], yb]), np.column_stack([u[1:], yb]), np.column_stack([u[:-1], ya])], 1)
        graine = int(abs(pts[0][0] * 7 + pts[0][1] * 13))
        quai = haut > 1.6
        for choix, teinte, moellon in ((ok & quai, PIERRE, True), (ok & ~quai, TERRE, False)):
            i = np.flatnonzero(choix)
            if len(i):
                vers(p[i], nn[i], teinte, uv[i], float(u[-1]), graine, moellon)
        # Une margelle au bord des quais : une vingtaine de mètres par pièce.
        i = 0
        while i < len(d):
            if not (ok[i] and quai[i]):
                i += 1
                continue
            j = i + 1
            while j < len(d) and ok[j] and quai[j] and u[j + 1] - u[i] < 22:
                j += 1
            ligne = LineString(pts[i:j + 1])
            if ligne.length > 1.5:
                bande = ligne.buffer(0.42, cap_style="flat", join_style="mitre", mitre_limit=2.0).difference(eau.plans[int(eau.arbre.nearest(ligne))])
                bande = bande.difference(eau.dessous.buffer(0.6)) if bande.intersects(eau.dessous) else bande
                for q in plat.morceaux(bande):
                    if q.area > 0.4:
                        dresser("margelle", q, 0.38, 0xDDD3C0)
            i = j

    for no, pont in enumerate(eau.ponts):
        dessus = pont.intersection(unary_union([p for p in eau.plans if p.intersects(pont)] or [Polygon()]))
        if dessus.is_empty or dessus.area < 4:
            continue
        rect = list(pont.minimum_rotated_rectangle.exterior.coords)[:4]
        cotes = [(math.dist(rect[k], rect[k + 1]), rect[k], rect[k + 1]) for k in range(2)]
        long, a, b = max(cotes)
        ux, uz = (b[0] - a[0]) / long, (b[1] - a[1]) / long
        nx, nz = -uz, ux
        cx, cz = pont.centroid.x, pont.centroid.y
        n = eau.niveau(dessus)
        for part in plat.morceaux(dessus.buffer(0.3)):
            s = [(x - cx) * ux + (z - cz) * uz for x, z in part.exterior.coords]
            s0, s1 = min(s) - 0.4, max(s) + 0.4
            if s1 - s0 < 2:
                continue
            pas = np.linspace(s0, s1, max(3, int(round((s1 - s0) / 1.6)) + 1))
            fer = demeures.pont_de_fer(pont)
            if fer:
                fer = [(x - cx) * ux + (z - cz) * uz for x, z in fer[1]]
                pas = np.sort(np.concatenate([pas] + [[q - 1.5, q - 1.45, q + 1.45, q + 1.5] for q in fer]))
            gauche, droite = [], []
            for q in pas:
                px, pz = cx + ux * q, cz + uz * q
                t = pont.intersection(LineString([(px - nx * 80, pz - nz * 80), (px + nx * 80, pz + nz * 80)]))
                bouts = [((x - px) * nx + (z - pz) * nz) for g in getattr(t, "geoms", [t]) if not g.is_empty for x, z in g.coords]
                e0, e1 = (min(bouts), max(bouts)) if bouts else (gauche[-1][3], droite[-1][3]) if gauche else (-3, 3)
                gauche.append((px + nx * e0, pz + nz * e0, 0, e0))
                droite.append((px + nx * e1, pz + nz * e1, 0, e1))
            gauche, droite = np.array(gauche), np.array(droite)
            yg, yd = T.y(gauche[:, 0], gauche[:, 1]) - 0.01, T.y(droite[:, 0], droite[:, 1]) - 0.01
            y = np.minimum(yg, yd)
            portee = s1 - s0
            arches = max(1, int(round(portee / 21.0)))
            haut_libre = float(np.median(y)) - n
            v = (pas - s0) / portee * arches
            t = np.clip((np.abs(v - np.floor(v) - 0.5) * 2) / (1 - 2.0 * arches / portee * 1.1), 0, 1.0001)
            pile = t >= 1.0
            if fer:
                pile = np.any([np.abs(pas - q) < 1.48 for q in fer], 0)
                bas = np.where(pile, n - 1.0, y - 0.9)                 # une poutre droite, sur ses piles de pierre
            elif haut_libre > 2.6:
                naissance = n + 0.9
                clef = y - 1.05
                bas = np.where(pile, n - 1.0, naissance + (clef - naissance) * np.sqrt(np.maximum(1 - t * t, 0)))
            else:
                bas = y - 0.7
            for cote, yy, sens in ((gauche, yg, -1), (droite, yd, 1)):
                m = len(pas) - 1
                p = np.stack([np.column_stack([cote[:-1, 0], bas[:-1], cote[:-1, 1]]), np.column_stack([cote[1:, 0], bas[1:], cote[1:, 1]]),
                              np.column_stack([cote[1:, 0], yy[1:], cote[1:, 1]]), np.column_stack([cote[:-1, 0], yy[:-1], cote[:-1, 1]])], 1)
                uv = np.stack([np.column_stack([pas[:-1], yy[:-1]]), np.column_stack([pas[1:], yy[1:]]), np.column_stack([pas[1:], yy[1:]]), np.column_stack([pas[:-1], yy[:-1]])], 1)
                pierre = pile[:-1] & pile[1:] if fer else np.ones(m, bool)
                for choix, teinte in ((pierre, 0xD8CCB4), (~pierre, ACIER)):
                    if choix.any():
                        vers(p[choix], np.tile([sens * nx, 0, sens * nz], (int(choix.sum()), 1)), teinte, uv[choix], long, no * 37 + 11, teinte != ACIER)
                # Le parapet, un peu en retrait du vide.
                bord = LineString(np.column_stack([cote[:, 0] - sens * nx * 0.2, cote[:, 1] - sens * nz * 0.2]))
                for k in range(max(1, int(round(bord.length / 22)))):
                    c = max(1, int(round(bord.length / 22)))
                    morceau = shapely.ops.substring(bord, k / c, (k + 1) / c, normalized=True)
                    if fer:
                        dresser("garde-corps", morceau.buffer(0.08, cap_style="flat"), 1.15, None)     # il ne se voit pas : le treillis est devant
                    else:
                        dresser("parapet", morceau.buffer(0.17, cap_style="flat"), 0.95, 0xE2D8C4)
            p = np.stack([np.column_stack([gauche[:-1, 0], bas[:-1], gauche[:-1, 1]]), np.column_stack([gauche[1:, 0], bas[1:], gauche[1:, 1]]),
                          np.column_stack([droite[1:, 0], bas[1:], droite[1:, 1]]), np.column_stack([droite[:-1, 0], bas[:-1], droite[:-1, 1]])], 1)
            pente = np.gradient(bas, pas)
            nn = np.column_stack([ux * pente[:-1], np.full(len(pas) - 1, -1.0), uz * pente[:-1]])
            nn /= np.linalg.norm(nn, axis=1, keepdims=True)
            vers(p, nn, DESSOUS_D_ACIER if fer else 0xB9AE9A, np.zeros((len(p), 4, 2)), 1.0, 0, False)
    return res, prismes


# --- Les bâtiments et les murs ------------------------------------------------------------------------------

def murs(p):
    """Chaque mur d'un prisme : [xa, za, xb, zb, vers dehors x, z, longueur, côté]."""
    cotes = p[8] if len(p) > 8 else []
    res, no = [], 0
    for a in p[4]:
        n = len(a) // 2
        for i in range(n):
            j = (i + 1) % n
            xa, za, xb, zb = a[2 * i], a[2 * i + 1], a[2 * j], a[2 * j + 1]
            long = math.hypot(xb - xa, zb - za)
            if long > 0.01:
                res.append((xa, za, xb, zb, (zb - za) / long, -(xb - xa) / long, long, cotes[no] if no < len(cotes) else 0))
            no += 1
    return res


def en_triangles(anneaux):
    """Les triangles qui remplissent un contour et ses trous."""
    tout = np.array([v for a in anneaux for v in a], float).reshape(-1, 2)
    fins = np.cumsum([len(a) // 2 for a in anneaux]).astype(np.uint32)
    return [int(v) for v in draper.mapbox_earcut.triangulate_float64(tout, fins)]


def ouvrir_le_chateau(prismes):
    """Sur la carte, la voie d'accès du château s'arrête un peu avant la face de la muraille : la porte de la Ville
    restait murée par 1,40 m de pierre. Le passage est prolongé ; l'autre moitié de la muraille va en fin de liste."""
    def contour(g):
        g = shapely.geometry.polygon.orient(g.simplify(0.05), 1.0)      # le sens que le jeu attend
        return [[r2(v) for c in r.coords[:-1] for v in c] for r in [g.exterior, *g.interiors]]

    voutes = [p for p in prismes if p[1] == MURAILLE and 2 < p[2] < 10 and p[3] > 20]
    j = next(j for j, p in enumerate(prismes) if p[1] == MURAILLE and p[2] < 0.5 and p[3] > 20)
    for voute in voutes:
        a = np.array(voute[4][0]).reshape(-1, 2)
        longs = sorted(range(4), key=lambda i: -math.dist(a[i], a[(i + 1) % 4]))
        i = longs[0]
        d = (a[(i + 1) % 4] - a[i]) / math.dist(a[i], a[(i + 1) % 4]) * 1.6
        q = [a[i] - d, a[(i + 1) % 4] + d, a[(i + 2) % 4] + d, a[(i + 3) % 4] - d]
        long = Polygon(q)
        mur = plat.polygone(prismes[j][4])
        reste = [g for g in plat.morceaux(mur.difference(long)) if g.area > 1]
        if len(reste) < 2:
            continue                                              # la porte des Champs reste close
        dessus = max(plat.morceaux(long.intersection(unary_union([mur, Polygon(a).buffer(0.03)]))), key=lambda g: g.area)
        voute[4] = contour(dessus)
        voute[5] = en_triangles(voute[4])
        mur = prismes[j]
        for n, g in enumerate(sorted(reste, key=lambda g: -g.area)):
            neuf = mur[:4] + [contour(g), en_triangles(contour(g))] + mur[6:]
            if n:
                prismes.append(neuf)
            else:
                prismes[j] = neuf


def genre(p, g):
    if p[0] == "x":
        return "borne"
    if p[1] == plat.TABLIER and p[2] < 0:
        return "tablier"
    epais = 2 * g.area / max(g.length, 0.01)
    if p[1] == MURAILLE and p[3] <= 10:
        return "muraille"
    if p[3] <= 3.3 and epais < 1.0 and not p[6] & 7:
        return "cloture" if p[2] < 0.5 else "lisse"
    return "bati"


def quantile(v, poids, q):
    i = np.argsort(v)
    c = np.cumsum(np.asarray(poids)[i])
    return float(np.asarray(v)[i][min(np.searchsorted(c, q * c[-1]), len(v) - 1)])


class Bati:
    """Donne à chaque bâtiment le niveau de son rez-de-chaussée, le même pour ses murs, son comble et son toit."""

    def __init__(self, T, prismes):
        self.T, self.prismes = T, prismes
        self.formes = [plat.polygone(p[4]) for p in prismes]
        self.genres = [genre(p, g) for p, g in zip(prismes, self.formes)]
        self.no = [i for i, g in enumerate(self.genres) if g == "bati"]
        self.arbre = STRtree([self.formes[i] for i in self.no])
        n = len(self.no)
        chef = list(range(n))

        def tete(i):
            while chef[i] != i:
                chef[i] = chef[chef[i]]
                i = chef[i]
            return i

        f = np.array([self.formes[i] for i in self.no], dtype=object)
        if n:
            a, b = self.arbre.query(f, predicate="intersects")
            ok = a < b
            a, b = a[ok], b[ok]
            commun = shapely.area(shapely.intersection(shapely.buffer(f[a], 0), shapely.buffer(f[b], 0)))
            aires = shapely.area(f)
            for i, j, c in zip(a, b, commun):
                p, q = prismes[self.no[i]], prismes[self.no[j]]
                petit = min(aires[i], aires[j])
                # Un comble sur ses murs, une pièce de décor collée à une façade, les parties d'une église.
                if c > 0.3 * petit or petit < 4 and (p[2] >= 0.5 or q[2] >= 0.5) or p[6] & q[6] & 4:
                    chef[tete(int(i))] = tete(int(j))
        groupes = {}
        for i in range(n):
            groupes.setdefault(tete(i), []).append(i)
        self.niveaux = np.zeros(n)
        for membres in groupes.values():
            self.niveaux[membres] = self._niveau([self.no[i] for i in membres])

    def _niveau(self, membres):
        T = self.T
        if any(self.prismes[i][1] == MURAILLE for i in membres):
            return NIVEAU_CHATEAU
        base = [i for i in membres if self.prismes[i][2] < 0.5]
        if etendue.ZONE == "ouest":
            connu = demeures.niveau_de(max((self.formes[i] for i in membres), key=lambda g: g.area))
            if connu is not None:
                return round(connu * 32) / 32
        if not base:
            c = max((self.formes[i] for i in membres), key=lambda g: g.area).representative_point()
            return round(float(T.y([c.x], [c.y])[0]) * 32) / 32
        m = np.array([w for i in base for w in murs(self.prismes[i])])
        t = np.array([0.2, 0.5, 0.8])
        x = (m[:, 0:1] + (m[:, 2:3] - m[:, 0:1]) * t + m[:, 4:5] * 0.7)
        z = (m[:, 1:2] + (m[:, 3:4] - m[:, 1:2]) * t + m[:, 5:6] * 0.7)
        y = T.y(x.ravel(), z.ravel()).reshape(x.shape)
        long = np.repeat(m[:, 6:7], 3, 1)
        rue = m[:, 7] == 0
        qui = rue if m[rue, 6].sum() > 3 else (m[:, 7] != 1 if m[m[:, 7] != 1, 6].sum() > 3 else np.ones(len(m), bool))
        v = quantile(y[qui].ravel(), long[qui].ravel(), 0.8)
        haut = max(self.prismes[i][3] for i in base)
        if haut < 0.6:
            return r2(quantile(y.ravel(), long.ravel(), 0.5))     # un quai de gare, un perron
        # Une remise adossée à un talus ne disparaît pas dessous.
        v = max(v, float(y.max()) - 0.55 * haut)
        return round(v * 32) / 32

    def sous(self, x, z, haut=None):
        """Le niveau du bâtiment qui porte ce point, ou None. `haut` : la hauteur où l'on s'attend à trouver le toit."""
        if not self.no:
            return None
        p = Point(x, z)
        i = self.arbre.query(p, predicate="intersects")
        if not len(i):
            k = int(self.arbre.nearest(p))
            if self.formes[self.no[k]].distance(p) > 3.0:
                return None
            i = [k]
        if haut is not None:
            i = sorted(i, key=lambda k: abs(self.prismes[self.no[k]][3] - haut))
        return float(self.niveaux[i[0]])

    def poses(self):
        """Les prismes avec leur niveau, ou le sol sous chaque coin."""
        rang = {i: k for k, i in enumerate(self.no)}
        res = []
        for i, (p, g, sorte) in enumerate(zip(self.prismes, self.formes, self.genres)):
            q = list(p) + [0] * (6 - len(p))
            while len(q) < 9:
                q.append([] if len(q) == 8 else 0)
            if sorte == "tablier":
                continue
            if sorte == "borne":
                q[2], q[3] = -2, 90
                res.append(q[:9] + [0])
            elif sorte == "bati":
                niveau = float(self.niveaux[rang[i]])
                q[2] = self._passage(i, g, q, niveau)
                res.append(q[:9] + [niveau] + q[9:])               # après le niveau, ses vitrines (poser_commerces.py)
            else:
                res.append(suivre(self.T, q, sorte))
        return [q for q in res if q]


    def _passage(self, i, g, p, niveau):
        """Une porte de ville, un porche : le sol monte dessous, la voûte monte avec lui."""
        if p[2] < 2.0:
            return p[2]
        c = g.representative_point()
        for k in self.arbre.query(c, predicate="intersects"):
            autre = self.no[int(k)]
            if autre != i and self.prismes[autre][2] < 0.5:
                return p[2]                                       # il est posé sur une maison, rien ne passe dessous
        x, z = np.array([q for a in p[4] for q in zip(a[0::2], a[1::2])] + [(c.x, c.y)]).T
        haut = float(self.T.y(x, z).max())
        libre = niveau + p[2] - haut
        voulu = min(p[2], 5.2) if p[1] == MURAILLE else 3.0
        if libre >= voulu or haut + voulu > niveau + p[3] - 0.8:
            return p[2]
        return r2(haut + voulu - niveau)


def au_plus_pres(anneaux):
    """Comme `en_triangles`, mais chaque triangle relie des coins voisins : sur une pente, un long triangle posé en
    travers du faîte passait devant la face du mur et la cachait."""
    g = Polygon(anneaux[0], anneaux[1:])
    if g.is_valid:
        ou = {}
        for k, q in enumerate(q for a in anneaux for q in a):
            ou.setdefault(q, k)
        tri = []
        for t in shapely.constrained_delaunay_triangles(g).geoms:
            a, b, c = [ou.get(q) for q in list(t.exterior.coords)[:3]]
            if None in (a, b, c):
                break
            tri += [a, b, c] if t.exterior.is_ccw else [a, c, b]
        else:
            return tri
    return en_triangles([[v for q in a for v in q] for a in anneaux])


def suivre(T, p, sorte):
    """Un mur, une haie, une grille : son pied et son faîte suivent le sol."""
    anneaux = []
    for a in p[4]:
        pts = [(a[k], a[k + 1]) for k in range(0, len(a), 2)]
        neuf = []
        for (xa, za), (xb, zb) in zip(pts, pts[1:] + pts[:1]):
            neuf.append((xa, za))
            n = int(math.hypot(xb - xa, zb - za) / 2.5)
            if n < 2:
                continue
            # On ne garde un point de plus que là où le sol plie.
            t = np.arange(0, n + 1) / n
            y = T.y(xa + (xb - xa) * t, za + (zb - za) * t)
            garde = [0]

            def couper(i, j):
                if j - i < 2:
                    return
                e = np.abs(y[i:j + 1] - np.linspace(y[i], y[j], j - i + 1))
                k = i + int(np.argmax(e))
                if e.max() > 0.14:
                    couper(i, k)
                    garde.append(k)
                    couper(k, j)

            couper(0, n)
            neuf += [(r2(xa + (xb - xa) * t[k]), r2(za + (zb - za) * t[k])) for k in garde[1:]]
        anneaux.append(neuf)
    tout = np.array([q for a in anneaux for q in a], float)
    tri = au_plus_pres(anneaux)
    if not tri:
        return None
    sol = T.y(tout[:, 0], tout[:, 1])
    y0, y1 = p[2], p[3]
    if sorte == "muraille":
        a = np.arange(16) * math.tau / 16
        tour = [T.y(tout[:, 0] + r * math.cos(k), tout[:, 1] + r * math.sin(k)) for r in (2.0, 4.5, 8.0) for k in a]
        haut, bas = np.max([sol, *tour[:32]], 0), np.min([sol, *tour], 0)
        # Au bord des douves ou de la falaise, la muraille ne dépasse de la rue que d'un parapet.
        sommet = haut + 1.1 if (haut - bas > 3.0).mean() > 0.4 else sol + y1
        # Le faîte d'un mur ne suit pas chaque creux : il descend d'un mètre tous les dix mètres, au plus.
        ecart = np.hypot(tout[:, 0:1] - tout[None, :, 0], tout[:, 1:2] - tout[None, :, 1])
        sommet = (sommet[None] - 0.1 * ecart).max(1)
        sol, y0 = sommet - y1, float((bas - sommet).min()) + y1 - 0.5
    elif y0 < 0.5:
        y0 = -0.35
    return [p[0], p[1], r2(y0), y1, [[v for q in a for v in q] for a in anneaux], tri, p[6], p[7], p[8] if len(tout) * 2 == sum(len(a) for a in p[4]) else [],
            [r2(v) for v in sol]]


def poser_les_toits(d, bati, T):
    """Toits, flèches et cheminées montent avec le bâtiment qui les porte."""
    ici = lambda x, z, haut: (lambda n: float(T.y([x], [z])[0]) if n is None else n)(bati.sous(x, z, haut))
    for t in d.get("toits", []):
        t[1] = r2(t[1] + ici(sum(t[3][0::2]) / 4, sum(t[3][1::2]) / 4, t[1]))
    for t in d.get("toitures", []):
        n = t[3]
        t[2] = r2(t[2] + ici(sum(t[4][0:3 * n:3]) / n, sum(t[4][1:3 * n:3]) / n, t[2]))
    for f in d.get("fleches", []):
        n = ici(f[1], f[2], f[3])
        f[3], f[5] = r2(f[3] + n), r2(f[5] + n)
    for c in d.get("cheminees", []):
        c[2] = r2(c[2] + ici(c[0], c[1], c[2]))


def prisme_plat(couleur, y0, y1, g, base):
    """Une pièce de maçonnerie fabriquée ici (margelle, parapet, ponton) ; sans couleur, on s'y cogne sans la voir."""
    g = shapely.geometry.polygon.orient(g, 1.0)   # le sens que le jeu attend, sinon les murs se voient de l'intérieur
    anneaux = [[r2(v) for q in list(a.coords)[:-1] for v in q] for a in [g.exterior, *g.interiors]]
    tout = np.array([v for a in anneaux for v in a]).reshape(-1, 2)
    tri = draper.mapbox_earcut.triangulate_float64(tout, np.cumsum([len(a) // 2 for a in anneaux]).astype(np.uint32))
    return ["b", couleur, y0, y1, anneaux, [int(v) for v in tri], 0, 0, [], base] if couleur is not None else \
        ["x", 0, y0, y1, anneaux, [int(v) for v in tri], 0, 0, [], base]


# --- Le centre, un carré du sud ------------------------------------------------------------------------------

def lire_couches(eau, d, zone, pave):
    """Les sols d'un morceau de ville, sans ce qui est au-dessus de l'eau : [forme, couleur, hauteur, style] ; et les pontons."""
    couches = [(zone, 0xC8C3BA, 0.0, 128)] if pave else []
    couches += [(plat.polygone(p[4]), p[1], p[3], p[6]) for p in d["prismes"] if p[0] == "s"]
    # L'ancienne butte de la Roche, bâtie à la main : le vrai relief la remplace, ses chemins restent.
    for couleur, plate, _ in d.get("facettes", []):
        if couleur == monuments.TERRE_CLAIRE:
            tris = [Polygon(q) for q in np.array(plate).reshape(-1, 3, 3)[:, :, [0, 2]]]
            couches += [(g, couleur, 0.05, 0) for g in plat.morceaux(unary_union([q.buffer(0.01) for q in tris if q.is_valid]))]
    if pave:
        couches += [(g, plat.TABLIER, 0.02, 0) for g in eau.ponts if zone.contains(g.centroid)]
    terre, pontons = [], []
    for g, couleur, haut, style in couches:
        reste, dessus = eau.retirer(g)
        terre += [(q, couleur, couche(haut, couleur), style) for q in plat.morceaux(reste) if q.area > 0.01]
        if dessus is not None and couleur in plat.PIETON | plat.PAVE:
            for q in plat.morceaux(dessus.buffer(-0.4).buffer(0.4)):
                if q.area > 3:
                    n = eau.niveau(q)
                    pontons.append(prisme_plat(0xB08D62, r2(n + 0.12), r2(n + 0.5), q, 0))
    return terre, pontons


def convertir(T, eau, d, pontons, autres_ouvrages):
    """Les murs, les toits et le mobilier d'un morceau de ville, posés sur le terrain."""
    eaux, debout = [], []
    for p in d["prismes"]:
        if p[0] == "e":
            g = plat.polygone(p[4])
            n = eau.niveau(g)
            eaux.append([p[0], p[1], r2(n + p[2]), r2(n + p[3]), p[4], p[5], p[6], 0, [], 0])
            for q in plat.morceaux(g.buffer(LECHE).difference(g).intersection(SABLES)):
                if q.area > 0.5:
                    eaux.append(["e", *prisme_plat(p[1], r2(n + p[2]), r2(n + p[3]), q, 0)[1:]])
        elif p[0] != "s":
            debout.append(p)
    for p in debout:
        if p[1] == monuments.BOIS_CLAIR and p[0] == "b":
            # Le garde-corps du belvédère était compté depuis l'ancienne butte.
            c = plat.polygone(p[4]).centroid
            h = monuments.hauteur(c.x, c.y) if monuments.ROCHE.contains(c) else 0.0
            p[2], p[3] = r2(p[2] - h), r2(p[3] - h)
    bati = Bati(T, debout)
    d["prismes"] = eaux + bati.poses() + pontons
    for _, g, y0, y1, couleur in autres_ouvrages:
        q = suivre(T, prisme_plat(couleur, y0, y1, g, 0), "cloture")
        if q:
            d["prismes"].append(q)
    d.pop("facettes", None)
    poser_les_toits(d, bati, T)
    abris = d.get("objets", {}).get("abribus", [])
    d["arbres"] = [a[:5] for a in d.get("arbres", []) if not any(sous_l_abri(a, b) for b in abris) and (etendue.ZONE == "sud" or au_sec(a, eau))]
    return d


def au_sec(arbre, eau):
    """Ni les pieds dans l'eau, ni dans la charpente d'un pont de fer, que le relevé laser a prise pour du feuillage."""
    ici = Point(arbre[0], arbre[1])
    return not len(eau.arbre.query(ici, predicate="within")) and not demeures.pont_de_fer(ici, 7.5)


def sous_l_abri(arbre, abri):
    """Un arbre planté dans un abribus : son tronc en crèverait le toit."""
    dx, dz = arbre[0] - abri[0], arbre[1] - abri[1]
    c, s = math.cos(abri[2]), math.sin(abri[2])
    return abs(dx * c + dz * s) < 2.0 and abs(dz * c - dx * s) < 1.15


def assembler(cases, sols, ouvrages_):
    """Pour chaque bloc, sa nappe de sol et sa nappe d'ouvrages."""
    corps = []
    for c in cases:
        corps.append(sols.get(c, Nappe()).octets(False))
        corps.append(ouvrages_.get(c, Nappe()).octets(True))
    return b"".join(corps)


# --- L'horizon ----------------------------------------------------------------------------------------------

LARGE = 20.0                  # maille de l'horizon


def terrain_lointain(T, chemin, eaux, region):
    """Toute la carte et ses lointains à gros traits : le terrain du jeu là où il existe, l'IGN de loin autour."""
    i, j = zip(*etendue.ICI["lointains"])
    x0, z0, x1, z1 = etendue.X0 + min(i) * COTE, etendue.Z0 + min(j) * COTE, etendue.X0 + (max(i) + 1) * COTE, etendue.Z0 + (max(j) + 1) * COTE
    nx, nz = int((x1 - x0) / LARGE), int((z1 - z0) / LARGE)
    x, z = np.meshgrid(x0 + np.arange(nx + 1) * LARGE, z0 + np.arange(nz + 1) * LARGE)
    d = np.load(chemin)
    n = 2 ** int(d["z"])
    from scipy.ndimage import gaussian_filter, map_coordinates
    g = gaussian_filter(np.nan_to_num(d["g"], nan=20.0), 1.2)
    u = ((cv.LON0 + x / cv.MX) + 180) / 360 * n - int(d["tx0"])
    v = (1 - np.arcsinh(np.tan(np.radians(cv.LAT0 - z / cv.MZ))) / math.pi) / 2 * n - int(d["ty0"])
    h = np.maximum(map_coordinates(g, [v * 512 - 0.5, u * 512 - 0.5], order=1, mode="nearest") - 15.5, 0.35)
    bx0, bz0 = T.x0 + 40, T.z0 + 40
    bx1, bz1 = T.x0 + (T.h.shape[1] - 1) * T.pas - 40, T.z0 + (T.h.shape[0] - 1) * T.pas - 40
    dedans = np.minimum(np.minimum(x - bx0, bx1 - x), np.minimum(z - bz0, bz1 - z))
    if etendue.ZONE != "sud":
        # La même marge autour d'une carte qui n'est plus un rectangle.
        shapely.prepare(region)
        dedans = 120 - shapely.distance(region, shapely.points(x, z))
    part = np.clip(dedans / 110, 0, 1)                                # tout au bord de la carte, c'est déjà celui du jeu
    h = np.where(part > 0, h + (T.y(x.ravel(), z.ravel()).reshape(x.shape) - h) * part, h)
    # Les rivières au même niveau de près et de loin : au moindre ressaut, on voit le ciel dessous. Hors de la carte, la
    # berge est à plat sur une maille et demie, pour que l'eau ne remonte nulle part le long de la rive.
    dans = lambda forme: shapely.contains_xy(forme, x, z)
    eaux, dehors = unary_union(eaux), ~dans(region.buffer(-1))
    h = np.where(dans(eaux.buffer(6)) | (dehors & dans(eaux.buffer(30))), cv.Y_EAU, h)
    # Au bord de la carte, on voit l'horizon de tout près : là, il est plus fidèle.
    ecart = np.where(dehors & dans(region.buffer(90)), 0.25, 1.1)
    ecart = np.where(dans(eaux.buffer(30)) & dans(region.exterior.buffer(65)), 0.01, ecart)
    rtin.PAVE, garde = 16, rtin.PAVE
    h, tri = rtin.simplifier(np.round(h * 64) / 64, ecart)
    rtin.PAVE = garde
    return draper.Terrain(h, tri, x0, z0, LARGE)


def silhouette(TL, d, case):
    """Un carré vu de loin : ses sols drapés, la masse des bois, une jupe tout autour, et ses boîtes posées au sol."""
    i, j = case
    x0, z0 = SUD.table["x0"] + i * COTE, SUD.table["z0"] + j * COTE
    couches, bois = [], []
    for couleur, haut, anneaux, _ in d["s"]:
        g = plat.polygone(anneaux)
        couches += [(q, couleur, float(haut), 0) for q in plat.morceaux(g) if q.area > 1]
        if haut > 0:
            bois += [(q, couleur, float(haut)) for q in plat.morceaux(g) if q.area > 1]
    N = nappes(TL, couches, lambda x, z: np.zeros((len(x), 1), int)).get((0,), Nappe())

    def rideau(pts, bas, haut, teinte, facteur, deux=False):
        a, b = pts[:-1], pts[1:]
        long = np.hypot(*(b - a).T)
        a, b, long = a[long > 0.05], b[long > 0.05], long[long > 0.05]
        if not len(a):
            return
        ya, yb = TL.y(a[:, 0], a[:, 1]), TL.y(b[:, 0], b[:, 1])
        n = np.column_stack([(b - a)[:, 1], np.zeros(len(a)), -(b - a)[:, 0]]) / long[:, None]
        q = np.stack([np.column_stack([a[:, 0], ya + bas, a[:, 1]]), np.column_stack([b[:, 0], yb + bas, b[:, 1]]),
                      np.column_stack([b[:, 0], yb + haut, b[:, 1]]), np.column_stack([a[:, 0], ya + haut, a[:, 1]])], 1)
        c = np.array(lineaire(teinte))
        c[:3] *= facteur
        for sens in ((1, -1) if deux else (1,)):
            for t in ((0, 1, 2), (0, 2, 3)):
                N.ajouter(q[:, t], np.repeat(n[:, None] * sens, 3, 1), np.tile(c, (len(a), 1)), np.zeros((len(a), 2)))

    for g, couleur, haut in bois:
        g = shapely.geometry.polygon.orient(g, 1.0)
        for a in [g.exterior, *g.interiors]:
            # L'anneau tourne dans le sens direct : le dehors est à (dz, −dx).
            rideau(np.asarray(shapely.segmentize(a, 40).coords), -1.0, haut, couleur, 0.75)
    # La jupe cache les fentes entre deux carrés. Rien sur l'eau, qui est partout au même niveau, ni sous le centre.
    secs = [s for s in d["s"] if s[0] != EAU_LOIN]
    sol = max(secs, key=lambda s: len(s[3]))[0] if secs else 0xA9C08C
    mouille = unary_union([plat.polygone(s[2]) for s in d["s"] if s[0] == EAU_LOIN] + [plat.CENTRE.buffer(-1)])
    tour = np.asarray(shapely.segmentize(box(x0, z0, x0 + COTE, z0 + COTE).exterior, 20).coords)
    for a, b in zip(tour[:-1], tour[1:]):
        if not mouille.contains(Point((a + b) / 2)):
            rideau(np.array([a, b]), -5.0, 0.0, sol, 0.9, True)
    for b in d["b"]:
        x, z = x0 + b[0] * 0.1, z0 + b[1] * 0.1
        r = min(b[2], b[3]) * 0.1
        y = TL.y([x, x - r, x + r, x, x], [z, z, z, z - r, z + r])
        b.append(int(round(float(y.mean()) * 10)))
    return en_json({"b": d["b"]}), N.octets(False)


# --- Tout d'un coup --------------------------------------------------------------------------------------------

def cases_du_monde(x, z):
    """Le centre par blocs de 160 m, le sud par carré et par quart de carré."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    centre = (np.abs(x) < 790.12) & (z < 850.0)
    i, j = np.floor((x - SUD.table["x0"]) / COTE), np.floor((z - SUD.table["z0"]) / COTE)
    if etendue.ZONE == "sud":
        i, j = np.clip(i, 0, SUD.table["colonnes"] - 1), np.clip(j, 0, SUD.table["rangs"] - 1)
    u = np.clip(np.floor((x - SUD.table["x0"] - i * COTE) / BLOC), 0, 1)
    v = np.clip(np.floor((z - SUD.table["z0"] - j * COTE) / BLOC), 0, 1)
    return np.where(centre[:, None], np.column_stack([np.zeros(len(x)), np.floor(x / BLOC), np.floor(z / BLOC), np.zeros(len(x)), np.zeros(len(x))]),
                    np.column_stack([np.ones(len(x)), i, j, u, v])).astype(int)


def travailler(tache):
    sorte, cle = tache
    try:
        if sorte == "centre":
            pontons = lire_couches(EAU, CENTRE, plat.CENTRE, True)[1]
            toits.en_croix(CENTRE)
            d = convertir(T, EAU, CENTRE, pontons, [a for a in AUTRES if plat.CENTRE.contains(a[1].centroid)])
            centre_apres(d, T)
            return tache, en_json(d), None, 0
        if sorte == "pave":
            # Le centre en quatre quartiers, coupés sur la grille des blocs.
            i, j = (int(v) for v in cle.split("_"))
            zone = box(-960 if i == 0 else 0, -960 if j == 0 else 160, 0 if i == 0 else 960, 160 if j == 0 else 960)
            terre, _ = lire_couches(EAU, CENTRE, plat.CENTRE, True)
            bords = bords_de_rue(CENTRE, plat.CENTRE)
            terre = caniveaux(terre, bords[0], plat.CENTRE)
            terre = [(q, *c[1:]) for c in terre if c[0].intersects(zone) for q in plat.morceaux(c[0] if zone.contains(c[0]) else c[0].intersection(zone)) if q.area > 0.003]
            sols = nappes(T, terre, cases_du_monde, bords, plat.CENTRE)
            cx, cz = zone.centroid.x, zone.centroid.y
            dedans = lambda k: k[0] == 0 and zone.contains(Point((k[1] + 0.5) * BLOC, (k[2] + 0.5) * BLOC))
            cases = sorted(k for k in set(sols) | set(OUVRAGES) if dedans(k))
            return tache, (len(cases),), assembler(cases, sols, OUVRAGES), sum(len(v) for s in sols.values() for v in s.p) // 3
        if sorte == "carre":
            i, j = (int(v) for v in cle.split("_"))
            x0, z0 = SUD.coin(cle)
            zone = etendue.hors_du_centre(box(x0, z0, x0 + COTE, z0 + COTE))
            d = SUD.lire("carres", cle)
            terre, pontons = lire_couches(EAU, d, zone, False)
            bords = bords_de_rue(d, zone)
            terre = caniveaux(terre, bords[0], zone)
            quart = lambda x, z: np.column_stack([np.ones(len(x)), np.full(len(x), i), np.full(len(x), j), np.asarray(x) >= x0 + BLOC, np.asarray(z) >= z0 + BLOC]).astype(int)
            sols = nappes(T, terre, quart, bords)
            d = convertir(T, EAU, d, pontons, [a for a in AUTRES if zone.contains(a[1].centroid)])
            cases = [(1, i, j, u, v) for u in (0, 1) for v in (0, 1)]
            return tache, presser(en_json(d)), presser(struct.pack("<I", 4) + assembler(cases, sols, OUVRAGES)), sum(len(v) for s in sols.values() for v in s.p) // 3
        i, j = (int(v) for v in cle.split("_"))
        b, sols = silhouette(TL, SUD.lire("loin", cle), (i, j))
        return tache, presser(b), presser(sols), 0
    except Exception:
        import traceback
        return tache, None, traceback.format_exc(), 0


def centre_apres(d, T):
    """Ce que le centre range à part : noms de lieux, chemin de ronde."""
    for r in d["reperes"]:
        r[3] = r2(r[3] + (NIVEAU_CHATEAU if r[0].startswith("Château d'Angers") else float(T.y([r[1]], [r[2]])[0])))
    for s in d["interieurs"]:
        if "haut" in s:
            s["haut"][1] = r2(s["haut"][1] + NIVEAU_CHATEAU)


def main():
    global T, TL, SUD, EAU, CENTRE, AUTRES, OUVRAGES, SABLES
    terrain, horizon, centre, sud, dossier = sys.argv[1:6]
    seuls = next((a.split("=")[1].split(",") for a in sys.argv[6:] if a.startswith("--seuls=")), None)
    voisins = next((a.split("=")[1] for a in sys.argv[6:] if a.startswith("--voisins=")), None)
    debut = time.time()
    dire = lambda *a: print("%5.1f s " % (time.time() - debut), *a, flush=True)
    T, CENTRE, SUD = draper.ouvrir(terrain), plat.lire_centre(centre), plat.Sud(sud)
    ouvrir_le_chateau(CENTRE["prismes"])
    eaux, tabliers, passages, sables = [], [], [], []
    autour = []
    if voisins:
        v = plat.Sud(voisins)
        pres = etendue.region(etendue.ICI["carres"]).buffer(600)
        autour = [v.lire("carres", c)["prismes"] for c in v.table["carres"] if pres.intersects(etendue.boite_du_carre(*(int(q) for q in c.split("_"))))]
    for liste in [CENTRE["prismes"]] + autour + [SUD.lire("carres", c)["prismes"] for c in SUD.table["carres"]]:
        for p in liste:
            if p[0] == "e":
                eaux.append(plat.polygone(p[4]))
            elif p[1] == plat.TABLIER and p[0] in "bs":
                tabliers.append(plat.polygone(p[4]))
            elif p[0] == "s" and p[1] in PASSAGES:
                passages.append(plat.polygone(p[4]))
            elif p[0] == "s" and p[1] == PLAGE and etendue.ZONE != "sud":
                sables.append(plat.polygone(p[4]))
    lointaines = [plat.polygone(s[2]) for c in SUD.table["loin"] for s in SUD.lire("loin", c)["s"] if s[0] == EAU_LOIN]
    rivieres = [g for g in plat.morceaux(unary_union([g.buffer(0.5) for g in lointaines])) if g.area > 60000]
    region = unary_union([plat.CENTRE.buffer(0.02, join_style="mitre"), etendue.region(etendue.ICI["carres"] | etendue.ICI["faits"])])
    EAU = Eau(T, eaux, tabliers, region.buffer(-0.5))
    dire("eau :", len(EAU.plans), "plans,", len(EAU.ponts), "ponts,", len(rivieres), "rivières au loin")
    SABLES = unary_union(sables) if sables else Polygon()
    OUVRAGES, AUTRES = ouvrages(T, EAU, cases_du_monde, passages, SABLES.buffer(4))
    dire("ouvrages :", sum(len(v) for s in OUVRAGES.values() for v in s.p) // 3, "triangles,", len(AUTRES), "margelles et parapets")
    TL = terrain_lointain(T, horizon, rivieres, region)
    dire("horizon :", len(TL.tri), "triangles")
    taches = [("pave", c) for c in ("0_0", "0_1", "1_0", "1_1")] + [("carre", c) for c in SUD.table["carres"]] + [("loin", c) for c in SUD.table["loin"]]
    if etendue.ZONE == "sud":
        taches.insert(4, ("centre", ""))
    if seuls:
        taches = [t for t in taches if t[0] in seuls or t[1] in seuls]
    parts = {"carres": {}, "loin": {}, "sols": {}, "sols_loin": {}}
    paves, total = {}, {"pave": 0, "centre": 0, "carre": 0, "loin": 0}
    os.makedirs(dossier, exist_ok=True)
    with Pool(4) as fils:
        for (sorte, cle), a, b, n in fils.imap_unordered(travailler, taches, chunksize=1):
            if a is None:
                sys.exit("%s %s : %s" % (sorte, cle, b))
            total[sorte] += n
            if sorte == "centre":
                with open(os.path.join(dossier, "angers_centre.json"), "wb") as f:
                    f.write(a)
            elif sorte == "pave":
                paves[cle] = (a[0], b)
            else:
                parts["carres" if sorte == "carre" else "loin"][cle] = a
                parts["sols" if sorte == "carre" else "sols_loin"][cle] = b
    dire("triangles de sol", total)
    if seuls:
        return
    ordre = lambda c: tuple(int(v) for v in c.split("_"))
    tete = {k: v for k, v in SUD.table.items() if k not in ("carres", "loin")}
    print(ecrire_paquet(os.path.join(dossier, etendue.ZONE + ".bin"), tete, {r: dict(sorted(v.items(), key=lambda q: ordre(q[0]))) for r, v in parts.items()}))
    # Le sol solide : les triangles du terrain, par dalles de 960 m.
    f = np.empty((len(T.tri), 3, 3), np.float32)
    f[:, :, 0], f[:, :, 2] = T.coins[:, :3, 0], T.coins[:, :3, 1]
    f[:, :, 1] = T.h[T.tri[:, 1::2], T.tri[:, 0::2]]
    if etendue.ZONE != "sud":
        f = f[shapely.dwithin(region, T.formes, 160.0)]                # personne ne va plus loin
    dalle = np.floor((f[:, :, [0, 2]].mean(1) - (T.x0, T.z0)) / 960).astype(int)
    solide = {}
    for d in np.unique(dalle, axis=0):
        solide["%d_%d" % tuple(d)] = f[(dalle == d).all(1)].tobytes()
    tete = {"version": 1, "source": "Relief : IGN, RGE ALTI (Licence Ouverte 2.0), via Mapterhorn", "x0": T.x0, "z0": T.z0, "pas": T.pas,
            "colonnes": T.h.shape[1], "rangs": T.h.shape[0], "zero": 15.5}
    pave = struct.pack("<I", sum(v[0] for v in paves.values())) + b"".join(v[1] for _, v in sorted(paves.items()))
    print(ecrire_paquet(os.path.join(dossier, "relief.bin"), tete, {"grille": {"": T.h.astype(np.float32).tobytes()}, "solide": solide, "centre": {"": pave}}))
    dire("fini", {f: round(os.path.getsize(os.path.join(dossier, f)) / 1e6, 2) for f in os.listdir(dossier)})


if __name__ == "__main__":
    main()
