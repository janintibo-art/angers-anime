"""Installe les terrasses devant les vrais cafés, bars et restaurants, là où le trottoir leur laisse la place.

Utilisation : python3 outils/commerces/poser_terrasses.py centre_a_plat.json sud_a_plat.bin terrain.npz trajets.json
              centre_sortie.json sud_sortie.bin
À lancer après poser_commerces.py. Une terrasse : [x, z, angle, toile], le long de la façade. `toile` choisit ses couleurs
(TOILES dans scripts/mobilier.gd) ; de 0 à 4, deux tables sous un parasol ; à partir de 10, un guéridon et deux chaises.
Rien ne gêne une porte, un arrêt, un rail, une roue de bus ou de taxi. Les passants, eux, contournent les tables : leurs
lignes font un détour, et là où aucun détour ne passe, il n'y a pas de terrasse.
"""
import collections
import json
import math
import os
import random
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import substring, unary_union
from shapely.strtree import STRtree

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI, os.path.join(ICI, ".."), os.path.join(ICI, "..", "transports"), os.path.join(ICI, "..", "relief")]
import construire_ville as cv  # noqa: E402
import draper  # noqa: E402
import equiper_sud as es  # noqa: E402
import metiers as mt  # noqa: E402

# La part de ces commerces qui sort ses tables, et jusqu'à combien de parasols.
SORTENT = {"cafe": (1.0, 4), "bar": (0.95, 4), "bistrot": (0.92, 4), "salon_the": (0.8, 2), "creperie": (0.9, 3), "pizzeria": (0.9, 3), "glacier": (0.85, 2),
           "burger": (0.75, 2), "monde": (0.6, 2), "japonais": (0.5, 2), "asiatique": (0.4, 1), "kebab": (0.5, 1), "sandwicherie": (0.45, 1), "tabac": (0.35, 1),
           "boulangerie": (0.2, 1), "patissier": (0.2, 1), "hotel": (0.25, 2)}
DEUX_RANGS = {"cafe", "bar", "bistrot", "creperie", "pizzeria"}
# Les sols du sud où l'on peut mettre une table ; au centre, tout est pavé, sauf l'herbe, le ballast et les quais.
PAVES = {0xCBC6BC, 0xD9CDB8, 0xE4D9C6, 0xC8C3BA}
INTERDITS = {0x86C95E, 0xBDB1A2, 0x4E5464, 0x8A8F9C, 0xF7F4EC}
# L'emprise d'une terrasse et d'un guéridon : longueur, profondeur, et le bas de son parasol.
GRANDE, PETITE = (3.6, 0.95, 1.6), (1.65, 0.7, 0.0)
GUERIDON = 10
MARGE = 0.85                                    # du bord des tables à la ligne des passants
RAYONS = {"voiture_garee": 2.4, "abribus": 3.0, "poteau_bus": 3.0, "distributeur": 2.4, "borne_taxi": 3.0, "poteau_tram": 1.0, "statue": 2.4, "fontaine": 2.4,
          "banc": 1.5, "borne_incendie": 1.0, "boite_lettres": 1.2, "lampadaire": 0.45, "potelet": 0.3, "arceau": 0.9, "feu": 0.6, "poubelle": 0.6}
# Les toiles de scripts/mobilier.gd, dans le même ordre : chaque maison prend la plus proche de sa devanture.
TOILES = [0xD94F4F, 0x2F6B4F, 0x2E4F8C, 0xD98A2B, 0x7A2F4A]


def forme(p):
    a = p[4]
    return Polygon(list(zip(a[0][0::2], a[0][1::2])), [list(zip(b[0::2], b[1::2])) for b in a[1:]]).buffer(0)


def ligne(l):
    return LineString(list(zip(l[0::2], l[1::2])))


def rectangle(m, d, n, pres, loin, long):
    """Un rectangle le long de la façade, centré en `m`, de `pres` à `loin` mètres du mur."""
    l = long * 0.5
    return Polygon([(m[0] + d[0] * s * l + n[0] * e, m[1] + d[1] * s * l + n[1] * e) for s, e in ((-1, pres), (1, pres), (1, loin), (-1, loin))])


def toile(teinte):
    def tons(c):
        r, v, b = (c >> 16) & 255, (c >> 8) & 255, c & 255
        s = max(r + v + b, 1)
        return np.array([r / s, v / s, b / s, max(r, v, b) / 900.0])
    return min(range(len(TOILES)), key=lambda k: float(np.abs(tons(TOILES[k]) - tons(teinte)).sum()))


class Rue:
    """Tout ce qui compte pour poser une table : les sols, ce qui gêne, les murs, les boutiques et les passants."""

    def __init__(self, sol):
        self.sol = sol
        self.paves, self.vetos, self.murs, self.gene, self.objets = [], [], [], [], []
        self.boutiques, self.lignes, self.prises = [], [], []

    def lire(self, d, centre):
        for p in d["prismes"]:
            if p[0] == "b":
                if p[2] < 2.2 and p[3] > 0.3:
                    self.murs.append(forme(p))
                for v in p[9] if len(p) > 9 else []:
                    self.panneau(v)
            elif p[0] == "s" and p[1] in PAVES:
                self.paves.append(forme(p))
            elif p[0] == "e" or p[0] == "s" and (p[6] & cv.STYLE_ROUTE or p[1] in INTERDITS):
                self.vetos.append(forme(p))
        for sorte, liste in d.get("objets", {}).items():
            if sorte != "terrasse":
                self.gene += [Point(o[0], o[1]).buffer(RAYONS.get(sorte, 0.8)) for o in liste]
                self.objets += [Point(o[0], o[1]).buffer(0.35) for o in liste]
        self.gene += [Point(a[0], a[1]).buffer(0.75) for a in d.get("arbres", [])]
        self.objets += [Point(a[0], a[1]).buffer(0.3) for a in d.get("arbres", [])]
        self.gene += [Point(v[0], v[1]).buffer(0.5 + 0.5 * v[2]) for v in d.get("vegetation", [])]
        for l in d.get("lignes", {}).get("pieton", []):
            if len(l) >= 4:
                self.lignes.append([ligne(l), l])

    def panneau(self, v):
        """Devant chaque porte, un couloir reste libre."""
        large = math.dist(v[:2], v[2:4])
        d = ((v[2] - v[0]) / large, (v[3] - v[1]) / large)
        n = (d[1], -d[0])
        if v[4] in (4, 5):
            self.gene.append(rectangle(((v[0] + v[2]) * 0.5, (v[1] + v[3]) * 0.5), d, n, 0.0, 4.5, large + 0.2))
        elif v[4] <= 3:
            xd = 0.8 + (large - 1.6) * v[8] * 0.25
            a, b = (float(self.sol.y(v[k] + n[0] * 0.45, v[k + 1] + n[1] * 0.45)) for k in (0, 2))
            if abs(a - b) > 0.25:
                xd = large - 0.8 if a > b else 0.8
            # Vue de la rue, la boutique se lit de b vers a.
            self.gene.append(rectangle((v[2] - d[0] * xd, v[3] - d[1] * xd), d, n, 0.0, 4.5, 1.2))
            self.boutiques.append((v, d, n, large))

    def indexer(self):
        self.i_paves, self.i_vetos, self.i_murs = STRtree(self.paves), STRtree(self.vetos), STRtree(self.murs)
        self.i_gene, self.i_objets, self.i_lignes = STRtree(self.gene), STRtree(self.objets), STRtree([l[0] for l in self.lignes])

    @staticmethod
    def touche(index, g, loin=0.0):
        return len(index.query(g, predicate="dwithin", distance=loin) if loin else index.query(g, predicate="intersects")) > 0

    def pave(self, g):
        if self.touche(self.i_vetos, g, 0.3):
            return False
        x, z = g.centroid.coords[0]
        if -790 < x < 790 and -610 < z < 850:
            return True
        qui = self.i_paves.query(g, predicate="intersects")
        return len(qui) > 0 and shapely.area(shapely.union_all(shapely.intersection(np.array(self.paves, object)[qui], g))) > 0.98 * g.area

    def possible(self, m, d, n, e, gabarit):
        """La place des tables à `e` mètres du mur, ou None."""
        long, profond, parasol = gabarit
        tables = rectangle(m, d, n, e - profond * 0.5, e + profond * 0.5, long)
        if self.touche(self.i_gene, tables) or not self.pave(tables):
            return None
        # On passe devant : ni mur, ni autre terrasse à moins d'un mètre et demi du côté de la rue.
        libre = rectangle(m, d, n, e - profond * 0.5, e + profond * 0.5 + 1.5, long)
        if self.touche(self.i_murs, libre) or any(libre.distance(q) < 0.15 for q in self.prises if abs(q.centroid.x - m[0]) + abs(q.centroid.y - m[1]) < 14):
            return None
        x, z = m[0] + n[0] * e, m[1] + n[1] * e
        if parasol and self.touche(self.i_murs, Point(x, z).buffer(parasol, quad_segs=4)):
            return None
        return None if float(self.sol.entre([x], [z], self.sol.raideur)[0][0]) > 0.075 else tables

    def rang(self, v, d, n, large, e, gabarit, sens):
        """Autant de tables que la façade en tient, en partant d'un bout."""
        long = gabarit[0]
        bord = 0.7 if long > 2 else 0.1
        suite, t = [], -bord + long * 0.5
        while t < large + bord - long * 0.5 + 1e-6 or not suite and large < long and t <= large * 0.5 + bord:
            q = t if sens > 0 else large - t
            m = (v[0] + d[0] * q, v[1] + d[1] * q)
            g = self.possible(m, d, n, e, gabarit)
            if g is None:
                t += 0.3
            else:
                suite.append((m, e, g))
                t += long + 0.3
        return suite

    def detours(self, tables):
        """Les lignes des passants, tables contournées : {rang de la ligne: son nouveau tracé}, ou None si l'une reste coincée."""
        if not tables:
            return {}
        ile = unary_union([g.buffer(MARGE, join_style="mitre") for g in tables])
        res = {}
        for k in self.i_lignes.query(ile, predicate="dwithin", distance=6.0):
            l = self.lignes[k][0]
            for bout in getattr(ile, "geoms", [ile]):
                l = self.contourner(l, bout, tables)
                if l is None:
                    return None
            if l is not self.lignes[k][0]:
                res[int(k)] = l
        return res

    def contourner(self, l, ile, tables):
        coupe = l.intersection(ile)
        if coupe.is_empty or coupe.length < 0.05:
            return l
        if ile.contains(Point(l.coords[0])) or ile.contains(Point(l.coords[-1])):
            return None
        ou = [l.project(Point(c)) for g in getattr(coupe, "geoms", [coupe]) for c in g.coords]
        d0, d1 = min(ou), max(ou)
        bord = ile.exterior
        a, b = sorted((bord.project(l.interpolate(d0)), bord.project(l.interpolate(d1))))
        court = substring(bord, a, b)
        long = LineString(list(substring(bord, b, bord.length).coords) + list(substring(bord, 0, a).coords))
        for chemin in sorted((court, long), key=lambda c: c.length):
            if chemin.length > 40 or chemin.length < 0.01:
                continue
            trace = chemin.buffer(0.3)
            if self.touche(self.i_murs, trace) or self.touche(self.i_objets, trace) or self.touche(self.i_vetos, chemin) and not self.touche(self.i_vetos, coupe):
                continue
            if any(q.distance(chemin) < 0.6 for q in self.prises):
                continue
            debut = list(substring(l, 0, d0).coords) if d0 > 0 else []
            fin = list(substring(l, d1, l.length).coords)
            pts = list(chemin.coords)
            if math.dist(pts[0], debut[-1] if debut else l.coords[0]) > math.dist(pts[-1], debut[-1] if debut else l.coords[0]):
                pts.reverse()
            return LineString([p for k, p in enumerate(debut + pts + fin) if k == 0 or math.dist(p, (debut + pts + fin)[k - 1]) > 0.02])
        return None

    def retenir(self, choix, detours):
        self.prises += [g for _, _, g in choix]
        for k, l in detours.items():
            self.lignes[k][0] = l
            self.lignes[k][1][:] = [round(c, 2) for p in l.coords for c in p]


def main():
    centre, sud, terrain, trajets, centre_sortie, sud_sortie = sys.argv[1:7]
    ville, paquet = json.load(open(centre, encoding="utf-8")), es.Paquet(sud)
    rue = Rue(draper.ouvrir(terrain))
    carres = {cle: paquet.carre(*(int(v) for v in cle.split("_"))) for cle in paquet.table["carres"]}
    rue.lire(ville, True)
    for d in carres.values():
        rue.lire(d, False)
    rails = [ligne(l) for l in ville["lignes"]["tram"] if len(l) >= 4]
    with open(trajets, encoding="utf-8") as f:
        rue.gene += [r.buffer(2.3) for r in rails] + [g.buffer(0.35) for g in es.balayages(json.load(f), [])]
    rue.gene += [Point(e["x"], e["z"]).buffer(3.6) for e in ville["interieurs"]]
    rue.gene += [Polygon(list(zip(a["contour"][0::2], a["contour"][1::2]))).buffer(0.4) for a in ville["auvents"]]
    rue.indexer()

    alea, bilan, posees = random.Random(49000), collections.Counter(), []
    boutiques = [b for b in rue.boutiques if mt.METIERS[b[0][5]]["cle"] in SORTENT]
    # Les cafés choisissent leur place avant les autres.
    boutiques.sort(key=lambda b: (-SORTENT[mt.METIERS[b[0][5]]["cle"]][0], b[0][0], b[0][1]))
    for v, d, n, large in boutiques:
        metier = mt.METIERS[v[5]]["cle"]
        part, maxi = SORTENT[metier]
        bilan["maisons"] += 1
        if alea.random() > part:
            continue
        choix, chemins, sorte = [], {}, GRANDE
        for gabarit, ecarts in ((GRANDE, (2.25, 2.7, 3.2, 1.9)), (PETITE, (0.72, 1.9, 2.4))):
            for e in ecarts:
                for sens in (1, -1):
                    suite = rue.rang(v, d, n, large, e, gabarit, sens)[:maxi if gabarit is GRANDE else 3]
                    while suite and len(suite) > len(choix):
                        c = rue.detours([g for _, _, g in suite])
                        if c is not None:
                            choix, chemins, sorte = suite, c, gabarit
                            break
                        suite = suite[:-1]
                if len(choix) >= min(maxi, max(1, int((large + 0.2) / (gabarit[0] + 0.3)))):
                    break
            if choix:
                break
        if not choix:
            bilan["pas la place"] += 1
            continue
        rue.retenir(choix, chemins)
        # Sur une place, un second rang.
        if sorte is GRANDE and metier in DEUX_RANGS and alea.random() < 0.6:
            for m, e, _ in list(choix):
                devant = rectangle(m, d, n, e + 2.0, e + 7.5, sorte[0])
                if len(choix) >= maxi or rue.touche(rue.i_murs, devant) or not rue.pave(devant):
                    continue
                g = rue.possible(m, d, n, e + 2.7, sorte)
                c = rue.detours([q for _, _, q in choix] + [g]) if g is not None else None
                if c is not None:
                    rue.retenir([(m, e + 2.7, g)], c)
                    choix.append((m, e + 2.7, g))
        bilan["parasols" if sorte is GRANDE else "guéridons"] += len(choix)
        bilan["avec terrasse"] += 1
        bilan["lignes détournées"] += len(chemins)
        angle = math.atan2(d[1], d[0])
        k = toile(v[6]) + (0 if sorte is GRANDE else GUERIDON)
        posees += [[round(m[0] + n[0] * e, 2), round(m[1] + n[1] * e, 2), round(angle, 2), k] for m, e, _ in choix]

    ville["objets"]["terrasse"] = []
    for t in posees:
        if -790 <= t[0] <= 790 and -610 <= t[1] <= 850:
            ville["objets"]["terrasse"].append(t)
            bilan["au centre"] += 1
            continue
        i, j = int((t[0] + 1440) // 320), int((t[1] - 850) // 320)
        c = paquet.carre(i, j)
        if c is not None:
            c.setdefault("objets", {}).setdefault("terrasse", []).append(t)
            paquet.change(i, j)
            bilan["au sud"] += 1
    if any(bilan[k] for k in ("au sud", "lignes détournées")):
        for cle in carres:
            paquet.change(*(int(v) for v in cle.split("_")))
    paquet.ecrire(sud_sortie)
    with open(centre_sortie, "w", encoding="utf-8") as f:
        json.dump(ville, f, ensure_ascii=False, separators=(",", ":"))
    print(dict(bilan), sorted(collections.Counter(t[3] for t in posees).items()))


if __name__ == "__main__":
    main()
