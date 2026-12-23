"""Refait les bâtiments du centre à leurs vraies dimensions, sans toucher au reste de la ville à plat.

Utilisation : python3 outils/ign/refaire_centre.py centre_a_plat.json dossier_brut_gare dossier_ign sortie.json
Chaque emprise garde sa place : seuls changent les hauteurs, les toits, les murs, les cheminées. Les monuments
(château, églises, théâtre, gare, maison d'Adam) et les murs où s'ouvre une porte gardent ce que le jeu attend d'eux.
"""
import collections
import json
import os
import sys
from multiprocessing import Pool

import shapely
from shapely import wkt as swkt
from shapely.geometry import Point, Polygon
from shapely.strtree import STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import construire_ville as cv  # noqa: E402
import batir  # noqa: E402

# Ce qui est sculpté par-dessus ses murs (scripts/monuments.gd, scripts/gare.gd) : un point dans chacun.
MONUMENTS = [(267.0, -34.5), (170.0, -42.0), (-33.0, 652.0), (-70.0, 660.0), (10.0, 650.0), (82.0, -6.0), (48.0, -14.0), (46.0, -43.0)]
# Les rues où subsistent des maisons à pans de bois.
PANS_DE_BOIS = ("Rue de l'Oisellerie", "Place Sainte-Croix", "Rue des Poëliers", "Place de la Laiterie", "Rue Beaurepaire", "Rue Saint-Laud",
                "Rue Saint-Aignan", "Rue Donadieu de Puycharic", "Montée Saint-Maurice")


def forme(p):
    a = p[4]
    return Polygon(list(zip(a[0][0::2], a[0][1::2])), [list(zip(b[0::2], b[1::2])) for b in a[1:]]).buffer(0)


class Chantier:
    """Reçoit les pièces d'un bâtiment, et sait de quel côté regarde chaque mur."""

    def __init__(self):
        self.s = cv.Sortie()
        self.toitures = []

    def silhouette(self, *_):
        pass

    def murs(self, no, poly, couleur, y0, y1, style, famille, sans_dessus):
        avant = len(self.s.prismes)
        self.s.prisme("b", couleur, y0, y1, poly, style=style, famille=famille)
        if style & cv.STYLE_FENETRES:
            VOISINS.habiller(self.s.prismes[avant:], no, y1)
        if sans_dessus:
            for p in self.s.prismes[avant:]:
                p[5] = []


def etudier(n):
    b = BASES[n]
    fiche = BAT.r.fiche(b["g"])
    volumes = [(c.poly, c) for c in BAT.volumes(b["g"], fiche)]
    return n, fiche, [c for _, c in volumes]


def monter(lot):
    res = []
    for n in lot:
        b = BASES[n]
        c = Chantier()
        graine = b["graine"]
        fac = BAT.facade(b["g"], b["fiche"], b["volumes"], b["classe"], b["nom"], graine, b["civil"], b["bois"])
        if b["portes"] and fac[2]:
            fac = (cv.TUFFEAU_CLASSIQUE, cv.nuance(cv.choix(cv.TUFFEAU, graine >> 3), graine), False, False)
        BAT.batir(c, b["numeros"], b["volumes"], b["fiche"], fac, graine, commerce=b["commerce"])
        res.append((n, c.s.prismes, c.toitures, c.s.cheminees, [], fac[0]))
    return res


def monter_eglise(g):
    c = Chantier()
    tour = BAT.eglise(c, g, cv.h32("%.0f %.0f" % (g.centroid.x, g.centroid.y)))
    return c.s.prismes, c.toitures, c.s.cheminees, c.s.fleches, tour


def main():
    global BASES, BAT, VOISINS
    source, brut, ign, sortie = sys.argv[1:5]
    d = json.load(open(source, encoding="utf-8"))
    P = d["prismes"]
    formes = [forme(p) if p[0] == "b" else None for p in P]
    BAT = batir.Batisseur(ign)

    # Les emprises : ce qui part du sol, assez haut et assez épais pour être une maison.
    qui = [i for i, p in enumerate(P) if p[0] == "b" and p[2] < 0.5 and p[3] > 2.2 and formes[i].area >= 9 and 2 * formes[i].area / formes[i].length > 1.0]
    garder, eglises = set(), set()
    for i in qui:
        p, g = P[i], formes[i]
        if p[1] == cv.SCHISTE or any(g.buffer(0.5).contains(Point(m)) for m in MONUMENTS):
            garder.add(i)
        elif p[6] & cv.STYLE_EGLISE and g.area > 100:
            eglises.add(i)
        elif p[6] & cv.STYLE_EGLISE or p[1] == cv.PIERRE_EGLISE:
            garder.add(i)
    refaire = [i for i in qui if i not in garder]
    index = STRtree([formes[i] for i in refaire])
    par_base = {i: k for k, i in enumerate(refaire)}

    # Ce qui est posé dessus part avec : combles, terrasses, édicules, corniches, toits, cheminées.
    retires = set(refaire)
    for i, p in enumerate(P):
        if p[0] != "b" or i in par_base or i in garder or p[2] < 0.5:
            continue
        g = formes[i]
        for k in index.query(g, predicate="intersects"):
            if formes[refaire[k]].intersection(g).area > 0.5 * g.area:
                retires.add(i)
                break
    tenus = STRtree([formes[i] for i in garder]) if garder else None

    def porte_ce_point(x, z):
        q = Point(x, z)
        return len(index.query(q, predicate="dwithin", distance=0.4)) > 0 and not len(tenus.query(q, predicate="intersects"))

    toits = [t for t in d["toits"] if not porte_ce_point(sum(t[3][0::2]) / 4, sum(t[3][1::2]) / 4)]
    cheminees = [c for c in d["cheminees"] if not porte_ce_point(c[0], c[1])]
    print("emprises", len(qui), "gardées", len(garder), "refaites", len(refaire), "; pièces retirées", len(retires) - len(refaire),
          "; toits", len(d["toits"]), "→", len(toits), "; cheminées", len(d["cheminees"]), "→", len(cheminees))

    # Ce que la carte en dit : classe et nom.
    fiches = []
    for o in cv.lire(brut, "buildings"):
        g = cv.vers_local(swkt.loads(o["wkt"])).buffer(0)
        if not g.is_empty:
            fiches.append((g, o.get("class") or "", cv.nom_de(o)))
    connus = STRtree([f[0] for f in fiches])
    axes, noms = [], collections.defaultdict(list)
    for o in cv.lire(brut, "segments"):
        l = cv.vers_local(swkt.loads(o["wkt"]))
        if o["subtype"] == "road" and l.geom_type == "LineString" and o.get("class") not in ("service", "steps", "cycleway", "track", "path"):
            axes.append(l)
            noms[cv.nom_de(o)].append(l)
    vieux = shapely.union_all([l for n in PANS_DE_BOIS for l in noms.get(n, [])]).buffer(9.0)
    portes = [Point(e["x"], e["z"]) for e in d["interieurs"]]
    BASES = []
    for i in [i for i in refaire if i not in eglises]:
        p, g = P[i], formes[i]
        classe, nom, com = "", "", 0.0
        for k in connus.query(g, predicate="intersects"):
            a = fiches[k][0].intersection(g).area
            if a > com:
                com, classe, nom = a, fiches[k][1], fiches[k][2]
        a = p[4][0]
        BASES.append({"g": g, "i": i, "graine": cv.h32("%.0f %.0f" % (a[0] * 10, a[1] * 10)), "classe": classe if com > 0.4 * g.area else "", "nom": nom,
                      "civil": p[7] == cv.MONUMENTAL or classe in batir.CIVILS, "commerce": bool(p[6] & cv.STYLE_COMMERCE),
                      "portes": any(q.distance(g) < 1.5 for q in portes)})
    with Pool(4) as fils:
        for n, fiche, volumes in fils.imap_unordered(etudier, range(len(BASES)), chunksize=40):
            BASES[n]["fiche"], BASES[n]["volumes"] = fiche, volumes
    fixes = sorted(garder | eglises)
    polys, hauteurs = [formes[i] for i in fixes], [P[i][3] for i in fixes]
    for b in BASES:
        b["numeros"] = list(range(len(polys), len(polys) + len(b["volumes"])))
        for c in b["volumes"]:
            if b["portes"] and any(q.distance(c.poly) < 1.5 for q in portes):
                c.h = max(c.h, 4.6 if b["commerce"] else 3.8)
            polys.append(c.poly)
            hauteurs.append(c.h)
        an = BAT.annee(b["g"], b["fiche"])
        b["bois"] = an < 1800 and b["g"].area < 230 and vieux.intersects(b["g"]) and b["graine"] % 100 < 42
    VOISINS = batir.Voisinage(polys, hauteurs, axes)
    neufs, familles = {}, collections.Counter()
    lots = [list(range(k, min(k + 60, len(BASES)))) for k in range(0, len(BASES), 60)]
    with Pool(4) as fils:
        for lot in fils.imap_unordered(monter, lots):
            for n, prismes, toitures, souches, fleches, famille in lot:
                neufs[BASES[n]["i"]] = (prismes, toitures, souches, fleches)
                familles[famille] += 1
    for i in sorted(eglises):
        *neufs[i], tour = monter_eglise(formes[i])
        print("église (%.0f, %.0f)" % (formes[i].centroid.x, formes[i].centroid.y), "%.0f m²" % formes[i].area, "clocher", tour and "(%.1f, %.1f) pointe %.1f m" % tour)

    # Chaque bâtiment reprend sa place dans la liste.
    sous_eglise = STRtree([formes[i] for i in sorted(eglises)])
    d["fleches"] = [f for f in d["fleches"] if not len(sous_eglise.query(Point(f[1], f[2]), predicate="dwithin", distance=3.0))]
    res, toitures = [], []
    for i, p in enumerate(P):
        if i in par_base:
            prismes, toiture, souches, fleches = neufs[i]
            res += prismes
            toitures += toiture
            cheminees += souches
            d["fleches"] += fleches
        elif i not in retires:
            res.append(p)
    d["prismes"], d["toits"], d["toitures"], d["cheminees"] = res, toits, toitures, cheminees
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print("volumes", len(polys) - len(fixes), "flèches", len(d["fleches"]), "prismes", len(P), "→", len(res), "toitures", len(toitures), "cheminées", len(cheminees))
    print("familles (époque, famille)", sorted(((k // 8, k % 8), v) for k, v in familles.items()))


if __name__ == "__main__":
    main()
