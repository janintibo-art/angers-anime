"""Relève ce qui se voit de loin : châteaux d'eau, antennes, cheminées d'usine, pylônes et lignes électriques, croix de chemin.

Utilisation : python3 outils/ign/relever_reperes.py dossier_ign terrain.npz donnees/reseau.json donnees/grands_reperes.json [--ajouter]
              (--ajouter, avec ANGERS_ZONE=ouest : ce que ce morceau de carte apporte de neuf rejoint le fichier, le reste ne bouge pas)
Les places viennent de la BD TOPO, les hauteurs du relevé laser quand il les voit (il manque souvent un mât trop fin),
sinon de l'altitude que donne la BD TOPO. scripts/grands_reperes.gd les dessine. Tout est en mètres au-dessus du sol.
"""
import json
import math
import os
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI, os.path.join(ICI, ".."), os.path.join(ICI, "..", "relief")]
import campagne  # noqa: E402
import construire_ville as cv  # noqa: E402
import draper  # noqa: E402
import planter  # noqa: E402
from releve import PAS, X0, Z0, Releve  # noqa: E402

ZERO = 15.5                      # l'altitude du zéro du jeu
CENTRE = box(-790, -610, 790, 850)
r1 = lambda v: round(float(v), 1)


class Relevage:
    def __init__(self, dossier, terrain):
        self.r, self.T, self.dossier = Releve(dossier), draper.ouvrir(terrain), dossier
        bas = (self.T.x0 + 20, self.T.z0 + 20)
        haut = (self.T.x0 + (self.T.h.shape[1] - 1) * self.T.pas - 20, self.T.z0 + (self.T.h.shape[0] - 1) * self.T.pas - 20)
        self.zone = box(*bas, *haut)

    def laser(self, x, z, rayon):
        """Les hauteurs relevées autour d'un point, et leur distance à ce point."""
        i, j, k = int((x - X0) / PAS), int((z - Z0) / PAS), int(rayon / PAS) + 1
        a = np.asarray(self.r.mnh[max(j - k, 0):j + k + 1, max(i - k, 0):i + k + 1], float) / 100
        zz, xx = np.meshgrid(np.arange(a.shape[0]), np.arange(a.shape[1]), indexing="ij")
        d = np.hypot(X0 + (max(i - k, 0) + xx) * PAS - x, Z0 + (max(j - k, 0) + zz) * PAS - z)
        dedans = d <= rayon
        return (a[dedans], d[dedans]) if dedans.any() else (np.zeros(1), np.zeros(1))       # hors du relevé

    def points(self, natures):
        """Les constructions ponctuelles de ces natures : x, z, hauteur d'après leur altitude (ou None)."""
        with open(os.path.join(self.dossier, "construction_ponctuelle.json"), encoding="utf-8") as f:
            for o in json.load(f):
                if o["nature"] not in natures:
                    continue
                g = shapely.from_wkt(o["wkt"])
                p = cv.vers_local(shapely.force_2d(g))
                if not self.zone.contains(p):
                    continue
                h = g.z - ZERO - float(self.T.y([p.x], [p.y])[0])
                yield p.x, p.y, h if h > 0 else None

    def chateaux_eau(self):
        """[x, z, rayon de la cuve, haut du bord, haut du toit, rayon du pied, bas de l'évasement, bas de la cuve]."""
        res = []
        for o in campagne.lire(self.dossier, "reservoir", self.zone):
            if o["nature"] != "Château d'eau":
                continue
            c = o["g"].centroid
            h, d = self.laser(c.x, c.y, 16)
            bord = np.percentile(h[d < 3.5], 40)
            # La cuve s'arrête là où le relevé retombe.
            anneaux = [(k, np.median(h[(d >= k) & (d < k + 0.6)])) for k in np.arange(1.0, 14.0, 0.5)]
            rayon = next((k for k, v in anneaux if v < 0.72 * bord), 5.0) + 0.1
            rive = float(np.median(h[(d > rayon - 1.6) & (d < rayon - 0.6)]))
            pied = min(math.sqrt(o["g"].area / math.pi), rayon)
            if rayon > 9:
                pied = 6.7                                       # les six coupes des Justices : leur pied est sur la carte
            elif pied > 0.75 * rayon and rive > 20:
                pied = 0.55 * rayon
            cuve = min(max(0.32 * rive, 3.0), 6.5)
            evase = (rayon - pied) * 0.93
            res.append([r1(c.x), r1(c.y), r1(rayon), r1(rive), r1(max(bord, rive + 0.6)), r1(pied), r1(rive - cuve - evase), r1(rive - cuve)])
        return res

    def antennes(self):
        """[x, z, haut du mât, son pied : 0 au sol, sinon le toit qui le porte]."""
        res = []
        for x, z, h in self.points(("Antenne",)):
            if math.dist((x, z), (177, 169)) < 5:
                continue                                         # la croix de la tour Saint-Aubin
            fiche = next((self.r.fiches[k] for k in self.r.index.query(Point(x, z), predicate="dwithin", distance=1.0)), None)
            vus, d = self.laser(x, z, 3)
            toit = float(np.percentile(vus[d < 2.5], 60)) if fiche is not None or (vus.max() > 20 and (h or 0) > 50) else 0.0
            if toit > 4:
                res.append([r1(x), r1(z), r1(min(max(h or 0, toit + 4), toit + 7)), r1(toit)])
            elif max(h or 0, vus[d < 1.5].max()) > 10:
                res.append([r1(x), r1(z), r1(max(h or 0, vus[d < 1.5].max())), 0])
        return res

    def cheminees(self):
        res = []
        for x, z, h in self.points(("Cheminée",)):
            vus, _ = self.laser(x, z, 6)
            h = float(vus.max()) if vus.max() > 15 else (h or 0)
            if h > 12 and not any(math.dist((x, z), c[:2]) < 6 for c in res):
                res.append([r1(x), r1(z), r1(h), r1(max(0.5, 0.028 * h))])
        return res

    def lignes(self):
        """Les pylônes [x, z, hauteur, direction de la ligne], et les portées entre deux pylônes [i, j]."""
        connus = [(o["g"].centroid, float(o.get("hauteur") or 0)) for o in campagne.lire(self.dossier, "pylone")]
        pylones, portees = [], []

        def numero(x, z):
            for k, p in enumerate(pylones):
                if math.dist((x, z), p[:2]) < 6:
                    return k
            h = next((h for c, h in connus if math.dist((x, z), (c.x, c.y)) < 12 and h > 0), 21.0)
            pylones.append([r1(x), r1(z), r1(h), []])
            return len(pylones) - 1

        for o in campagne.lire(self.dossier, "ligne_electrique"):
            for l in getattr(o["g"], "geoms", [o["g"]]):
                pts = list(l.coords)
                for a, b in zip(pts, pts[1:]):
                    if self.zone.contains(Point(a)) and self.zone.contains(Point(b)) and math.dist(a, b) > 8:
                        i, j = numero(*a), numero(*b)
                        if i != j and [i, j] not in portees and [j, i] not in portees:
                            portees.append([i, j])
                            for k in (i, j):
                                pylones[k][3].append(math.atan2(b[1] - a[1], b[0] - a[0]) % math.pi)
        for p in pylones:
            # La direction moyenne des lignes qui s'y accrochent.
            u = sum(np.exp(2j * v) for v in p[3])
            p[3] = round(float(np.angle(u) / 2) % math.pi, 3)
        return pylones, portees

    def croix(self, reseau):
        """Les croix de chemin, écartées des chaussées : [x, z, direction de la route]."""
        with open(reseau, encoding="utf-8") as f:
            rues = [(LineString(list(zip(r[9::2], r[10::2]))), r[3]) for r in json.load(f)["rues"]]
        index = STRtree([l for l, _ in rues])
        gene = planter.Obstacles([l.buffer(w / 2 + 1.5) for l, w in rues] + [f["g"].buffer(0.9) for f in self.r.fiches if self.zone.contains(f["g"].centroid)])
        res = []
        for x, z, _ in self.points(("Croix",)):
            p = Point(x, z)
            if CENTRE.contains(p):
                continue
            if gene.dedans([(x, z)])[0]:
                bord = gene.autour(p, 6.0).boundary
                p = bord.interpolate(bord.project(p))
                if math.dist((x, z), (p.x, p.y)) > 5 or gene.dedans([(p.x, p.y)])[0] and gene.autour(p).buffer(-0.05).contains(p):
                    continue
            l = rues[index.nearest(p)][0]
            q = l.interpolate(l.project(p))
            res.append([r1(p.x), r1(p.y), round(math.atan2(q.y - p.y, q.x - p.x), 2)])
        return res


def ajouter(d, neuf):
    """Joint aux repères déjà relevés ceux qui n'y sont pas : deux morceaux de carte voient parfois le même."""
    def connu(liste, p):
        return next((k for k, q in enumerate(liste) if math.dist(p[:2], q[:2]) < 12), None)

    for nom in ("chateaux_eau", "antennes", "cheminees", "croix"):
        d[nom] += [p for p in neuf[nom] if connu(d[nom], p) is None]
    rang = []
    for p in neuf["pylones"]:
        k = connu(d["pylones"], p)
        if k is None:
            k = len(d["pylones"])
            d["pylones"].append(p)
        rang.append(k)
    for i, j in ((rang[a], rang[b]) for a, b in neuf["portees"]):
        if i != j and [i, j] not in d["portees"] and [j, i] not in d["portees"]:
            d["portees"].append([i, j])
    return d


def main():
    dossier, terrain, reseau, sortie = sys.argv[1:5]
    r = Relevage(dossier, terrain)
    pylones, portees = r.lignes()
    d = {"version": 1, "source": "IGN, BD TOPO et LiDAR HD (Licence Ouverte 2.0)", "chateaux_eau": r.chateaux_eau(), "antennes": r.antennes(), "cheminees": r.cheminees(),
         "pylones": pylones, "portees": portees, "croix": r.croix(reseau)}
    if "--ajouter" in sys.argv:
        with open(sortie, encoding="utf-8") as f:
            d = ajouter(json.load(f), d)
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print({k: len(v) for k, v in d.items() if isinstance(v, list)})
    for nom in ("chateaux_eau", "cheminees"):
        for v in d[nom]:
            print("  ", nom, v)


if __name__ == "__main__":
    main()
