"""Range la carte du royaume pour le jeu : la peinture, les maisons en volume, les noms et les boutiques.

    python3 fabriquer_carte.py centre.json sud.bin,ouest.bin relief.bin dossier_ign[,…] segments.json[,…] dossier_peint donnees/carte.bin

  dossier_ign   : les couches de la carte de l'IGN (ign/telecharger_plan.py), un dossier par morceau de carte
  dossier_peint : ce qu'a écrit peindre_carte.py

Un seul fichier (scripts/paquet.gd le lit morceau par morceau) :
  image/ensemble, image/i_j   la vue d'ensemble et les carreaux peints de 800 m, en WebP
  relief                      une altitude tous les 20 m, en demi-précision
  volume/i_j                  par carré de 400 m, les maisons : sommets (x, hauteur au-dessus du pied, z), puis (altitude
                              du pied, couleur du mur ou du toit), triangles, et traits d'encre des arêtes
  noms, boutiques             en JSON
Dépendances : pip install numpy pillow shapely zstandard
"""
import io
import json
import math
import os
import re
import struct
import sys

import numpy as np
import shapely
from PIL import Image
from shapely.ops import linemerge
from shapely.strtree import STRtree

ICI = os.path.dirname(os.path.abspath(__file__))
for d in ("", "../relief", "../commerces", "../ign"):
    sys.path.insert(0, os.path.join(ICI, d))
import maison_adam  # noqa: E402
import metiers  # noqa: E402
import peindre_carte as pc  # noqa: E402
import plat  # noqa: E402
import poser_ville  # noqa: E402

COTE = 400.0
PAS_RELIEF = 20.0
MX, MZ = 111320 * math.cos(math.radians(47.4705)), 110950.0


def code(c):
    return float((int(c[0]) << 16) + (int(c[1]) << 8) + int(c[2]))


def teinte_mur(c):
    v = pc.rvb(c)
    v = v * 0.72 + np.array([250, 238, 212]) * 0.28
    return code(np.clip(v, 0, 255))


def teinte_toit(c, x, z):
    """Deux toits voisins n'ont jamais tout à fait la même couleur."""
    k = 0.90 + 0.17 * pc.hasard(x * 3, z * 3)
    v = np.array(pc.tuile(c, 0.78), float) * k + np.array([3, 0, -4]) * (pc.hasard(z, x) - 0.5) * 3
    return code(np.clip(v, 0, 255))


class Volumes:
    """Les maisons, rangées par carré."""

    def __init__(self, relief):
        self.relief, self.lots = relief, {}

    def sol(self, x, z):
        r = self.relief
        i = int(np.clip((x - r.x0) / r.pas, 0, r.h.shape[1] - 1))
        j = int(np.clip((z - r.z0) / r.pas, 0, r.h.shape[0] - 1))
        return float(r.h[max(j - 2, 0):j + 3, max(i - 2, 0):i + 3].mean())

    def lot(self, x, z):
        i, j = math.floor((x - pc.X0) / COTE), math.floor((z - pc.Z0) / COTE)
        if not (0 <= i < pc.LARGE / COTE and 0 <= j < pc.HAUT / COTE):
            return None
        return self.lots.setdefault((i, j), {"v": [], "u": [], "t": [], "l": [], "n": 0, "x": pc.X0 + (i + 0.5) * COTE, "z": pc.Z0 + (j + 0.5) * COTE})

    def ajouter(self, x, z, sommets, pied, couleur, triangles, traits):
        """sommets : [x, y, z] ; une seule couleur, ou une par sommet."""
        q = self.lot(x, z)
        if q is None or not len(sommets):
            return
        s = np.array(sommets, float)
        s[:, 0] -= q["x"]
        s[:, 2] -= q["z"]
        q["v"].append(np.round(s * 8) / 8)
        c = np.full(len(s), couleur) if np.isscalar(couleur) else np.array(couleur)
        q["u"].append(np.stack([np.full(len(s), round(pied * 8) / 8), c], -1))
        q["t"].append(np.array(triangles, np.int64).reshape(-1) + q["n"])
        q["l"].append(np.array(traits, np.int64).reshape(-1) + q["n"])
        q["n"] += len(s)

    def octets(self):
        res = {}
        for (i, j), q in self.lots.items():
            v, u, t, l = (np.concatenate(q[k]) for k in "vutl")
            res[f"{i}_{j}"] = struct.pack("<III", len(v), len(t), len(l)) + v.astype("<f4").tobytes() + u.astype("<f4").tobytes() + t.astype("<i4").tobytes() + l.astype("<i4").tobytes()
        return res


def tourner(a, b, c, vers):
    """Le triangle dans le sens où Godot le voit de face."""
    n = np.cross(np.subtract(b, a), np.subtract(c, a))
    return (n @ vers) > 0


def murs(V, pres):
    """Les murs qu'on voit : un mur mitoyen caché par une maison au moins aussi haute n'est pas construit."""
    maisons = []
    for d in pres:
        for p in d["prismes"]:
            if p[0] != "b" or p[3] - p[2] < 1.4 or p[2] > 40:
                continue
            g = plat.polygone(p[4])
            if g.is_empty or g.area < 6 or g.buffer(-0.45).is_empty:
                continue
            if p[2] > 3.0 and p[3] - p[2] < 2.2:
                continue           # balcons, auvents, garde-corps
            maisons.append((p, g))
    arbre = STRtree([g for _, g in maisons])
    haut = np.array([p[3] for p, _ in maisons])
    bas = np.array([p[2] for p, _ in maisons])
    points, a_qui = [], []
    for k, (p, g) in enumerate(maisons):
        for a, anneau in enumerate(p[4]):
            q = np.array(anneau, float).reshape(-1, 2)
            r = np.roll(q, -1, 0)
            d = r - q
            l = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)
            m = (q + r) / 2
            n = np.stack([d[:, 1], -d[:, 0]], -1) / l[:, None]
            aire = float((q[:, 0] * r[:, 1] - r[:, 0] * q[:, 1]).sum())
            n *= 1 if (aire > 0) == (a == 0) else -1
            for i in range(len(q)):
                points.append((m[i, 0] + n[i, 0] * 0.35, m[i, 1] + n[i, 1] * 0.35, n[i, 0], n[i, 1]))
                a_qui.append(k)
    points, a_qui = np.array(points), np.array(a_qui)
    qui, ou = arbre.query(shapely.points(points[:, :2]), predicate="within")
    bon = (ou != a_qui[qui]) & (haut[ou] >= haut[a_qui[qui]] - 0.6) & (bas[ou] <= bas[a_qui[qui]] + 0.5)
    cache = np.zeros(len(points), bool)
    cache[qui[bon]] = True
    print("maisons", len(maisons), "murs", len(points), "vus", int((~cache).sum()), flush=True)
    k0 = 0
    for p, g in maisons:
        c = g.representative_point()
        pied = V.sol(g.centroid.x, g.centroid.y)
        y0, y1 = (-2.5 if p[2] < 1.0 else p[2]), p[3]
        som, tri, tr = [], [], []
        plat_ = bool(p[5])
        debut = []
        for a, anneau in enumerate(p[4]):
            q = np.array(anneau, float).reshape(-1, 2)
            n = len(q)
            base = len(som)
            debut.append(base)
            for x, z in q:
                som += [(x, y0, z), (x, y1, z)]
            vus = ~cache[k0:k0 + n]
            nor = points[k0:k0 + n, 2:]
            k0 += n
            for i in range(n):
                if not vus[i]:
                    continue
                j = (i + 1) % n
                b0, h0, b1, h1 = base + 2 * i, base + 2 * i + 1, base + 2 * j, base + 2 * j + 1
                vers = np.array([nor[i, 0], 0, nor[i, 1]])
                if tourner(som[b0], som[b1], som[h1], vers):
                    tri += [b0, h1, b1, b0, h0, h1]
                else:
                    tri += [b0, b1, h1, b0, h1, h0]
                if plat_:
                    tr += [h0, h1]
                if not vus[i - 1] or nor[i] @ nor[i - 1] < 0.86:
                    tr += [b0, h0]
                if not vus[j]:
                    tr += [b1, h1]
        couleurs = [teinte_mur(p[1])] * len(som)
        if plat_:
            # Le toit plat, avec ses propres sommets : il n'a pas la couleur des murs.
            pts = [xy for anneau in p[4] for xy in np.array(anneau, float).reshape(-1, 2)]
            base = len(som)
            som += [(x, y1, z) for x, z in pts]
            couleurs += [code((226, 211, 178))] * len(pts)
            for t in np.array(p[5], int).reshape(-1, 3):
                a_, b_, c_ = (base + int(v) for v in t)
                tri += [a_, c_, b_] if tourner(som[a_], som[b_], som[c_], np.array([0, 1, 0])) else [a_, b_, c_]
        V.ajouter(c.x, c.y, som, pied, couleurs, tri, tr)


def toits(V, pres):
    for d in pres:
        for t in d.get("toitures", []) + maison_adam.pour_la_carte(d):
            pts = np.array(t[4], float).reshape(-1, 3)
            som = np.stack([pts[:, 0], t[2] + pts[:, 2], pts[:, 1]], -1)
            pied = V.sol(pts[:, 0].mean(), pts[:, 1].mean())
            tri, tr, aretes = [], [], {}
            nor = []
            faces = np.array(t[5], int).reshape(-1, 3)
            for k, (a, b, c) in enumerate(faces):
                n = np.cross(som[b] - som[a], som[c] - som[a])
                if n[1] > 0:
                    tri += [a, c, b]
                else:
                    tri += [a, b, c]
                    n = -n
                nor.append(n / max(np.linalg.norm(n), 1e-9))
                for u, v in ((a, b), (b, c), (c, a)):
                    aretes.setdefault((min(u, v), max(u, v)), []).append(k)
            for (u, v), lot in aretes.items():
                if len(lot) == 1 or nor[lot[0]] @ nor[lot[1]] < 0.93:
                    tr += [u, v]
            V.ajouter(pts[:, 0].mean(), pts[:, 1].mean(), som, pied, teinte_toit(t[0], pts[0, 0], pts[0, 1]), tri, tr)
            pignons = np.array(t[6], int).reshape(-1, 3)
            if len(pignons):
                tri = [v for a, b, c in pignons for v in (a, b, c, a, c, b)]
                V.ajouter(pts[:, 0].mean(), pts[:, 1].mean(), som, pied, teinte_mur(t[1]), tri, [])
        for f in d.get("fleches", []):
            teinte, x, z, y, r, h, n = f[:7]
            som = [(x + r * math.cos(k * math.tau / n), y, z + r * math.sin(k * math.tau / n)) for k in range(n)] + [(x, y + h, z)]
            tri = [v for k in range(n) for v in ((k + 1) % n, k, n)]
            if not tourner(som[tri[0]], som[tri[1]], som[tri[2]], np.array([-1.0, 0, 0]) if som[0][0] < x else np.array([-1.0, 0, 0])):
                tri = [v for k in range(n) for v in (k, (k + 1) % n, n)]
            V.ajouter(x, z, som, V.sol(x, z), teinte_toit(teinte, x, z), tri, [v for k in range(n) for v in (k, n)])


# --- Les noms --------------------------------------------------------------------------------------------------

GRANDES = {"motorway": 0, "trunk": 0, "primary": 1, "secondary": 1, "tertiary": 2, "pedestrian": 3, "residential": 4, "living_street": 4, "unclassified": 4}


def noms_des_rues(fichiers, zone):
    """[nom, x, z, angle en degrés, importance de 0 à 4, longueur droite] : là où la rue est assez droite pour porter son nom."""
    rues = {}
    for classe, pts, nom, sorte in pc.lire_voies(fichiers):
        if sorte == "road" and nom and classe in GRANDES:
            q = rues.setdefault(nom, [GRANDES[classe], []])
            q[0] = min(q[0], GRANDES[classe])
            q[1].append(shapely.LineString(pts))
    res = []
    for nom, (rang, lignes) in rues.items():
        if re.match(r"^[ADN] ?\d+", nom):
            continue
        u = shapely.intersection(shapely.union_all(lignes), zone)
        for l in plat.traits(u):
            if l.length < 45:
                continue
            fois = max(1, round(l.length / (900 if rang < 3 else 700)))
            for k in range(fois):
                # Le bout le plus droit de chaque portion.
                a, b = l.length * k / fois, l.length * (k + 1) / fois
                fenetre = min(b - a, 9.0 * len(nom))
                mieux = None
                for s in np.linspace(a, b - fenetre, 9):
                    p, q = l.interpolate(s), l.interpolate(s + fenetre)
                    droit = p.distance(q) / max(fenetre, 1)
                    if mieux is None or droit > mieux[0] + 0.004:
                        mieux = (droit, p, q, s)
                droit, p, q, s = mieux
                m = l.interpolate(s + fenetre / 2)
                angle = math.degrees(math.atan2(q.y - p.y, q.x - p.x))
                angle = (angle + 90) % 180 - 90
                res.append([nom, round(m.x, 1), round(m.y, 1), round(angle, 1), rang, round(p.distance(q))])
    # Deux tronçons voisins de la même rue ne portent le nom qu'une fois.
    res.sort(key=lambda r: (-r[5]))
    garde = {}
    for r in res:
        if all(math.hypot(r[1] - o[1], r[2] - o[2]) > 380 for o in garde.get(r[0], [])):
            garde.setdefault(r[0], []).append(r)
    return sorted((r for l in garde.values() for r in l), key=lambda r: (r[4], -r[5]))


def lire_ign(dossiers, nom):
    for dossier in dossiers.split(","):
        with open(os.path.join(dossier, nom + ".json"), encoding="utf-8") as f:
            for o in json.load(f):
                g = shapely.force_2d(shapely.from_wkt(o["wkt"]))
                yield o, shapely.transform(g, lambda p: np.stack([(p[:, 0] + 0.556) * MX, -(p[:, 1] - 47.4705) * MZ], -1))


def bien_ecrit(nom):
    nom = re.sub(r"^(les|la|le|l'|l’)(?=[ A-ZÉÎ])", lambda m: m.group(1).capitalize() if m.group(1) != "l'" else "L'", nom)
    return nom.replace("Erigné", "Érigné").replace("Quartier du ", "").replace("Quartier les ", "Les ")


def noms_des_lieux(ign, zone):
    """[nom, x, z, sorte, importance] : c ville, q quartier, l lieu-dit, p place ou jardin, e eau."""
    res, vus = [], set()

    def poser(nom, x, z, sorte, rang):
        nom = bien_ecrit(nom)
        if nom.lower() in vus or not zone.contains(shapely.Point(x, z)):
            return
        vus.add(nom.lower())
        res.append([nom, round(x, 1), round(z, 1), sorte, rang])

    res.append(["Angers", 150, 480, "c", 1])
    for nom, x, z in (("La Loire", 1240, 5720), ("La Loire", -1100, 6230), ("La Maine", -640, 40), ("La Maine", -2010, 1870), ("La Maine", -3130, 3130), ("Le Louet", 700, 7270), ("Le Louet", 2390, 6640), ("L'Authion", 900, 4900)):
        res.append([nom, x, z, "e", 1])
    for o, g in lire_ign(ign, "zone_d_habitation"):
        n, rang = o.get("toponyme"), int(o.get("importance") or 6)
        if not n or re.search(r"Résidence|Cité d|Centre Ville|Caserne|HLM|Lotissement", n):
            continue
        c = g.representative_point()
        if rang == 1:
            poser(n, c.x, c.y, "c", 1)
        elif re.match(r"Hôtel|Logis|Villa|Résidence|Centre|Castel|Clos|Le Clos", n):
            continue
        elif o.get("nature") in ("Quartier", "Château") and (rang < 6 or n in ("Gare", "Madeleine", "Lafayette", "Eble", "Bellevue")):
            poser(n, c.x, c.y, "q" if o.get("nature") == "Quartier" else "l", rang)
        elif o.get("nature") != "Quartier":
            poser(n, c.x, c.y, "l", rang)
    for couche in ("lieu_dit_non_habite", "detail_orographique", "plan_d_eau"):
        for o, g in lire_ign(ign, couche):
            if o.get("toponyme"):
                c = g.representative_point()
                poser(o["toponyme"], c.x, c.y, "e" if couche == "plan_d_eau" else "l", 4)
    for o, g in lire_ign(ign, "zone_d_activite_ou_d_interet"):
        if o.get("toponyme") and o.get("nature") in ("Espace public", "Parc de loisirs", "Point de vue") and not re.search(r"^Porte|Parvis|Aire", o["toponyme"]):
            c = g.representative_point()
            poser(o["toponyme"], c.x, c.y, "p", int(o.get("importance") or 5))
    return sorted(res, key=lambda r: ("cqeplx".index(r[3]), r[4]))


def boutiques(pres):
    """[x, z, métier, nom] : les vraies devantures du jeu, avec leur enseigne inventée."""
    b = metiers.bandes()
    res = []
    for d in pres:
        for p in d["prismes"]:
            for q in (p[9] if p[0] == "b" and len(p) > 9 else []):
                if q[10] < 0 or metiers.METIERS[q[5]]["cle"] == "vacant":
                    continue
                nom = " ".join(b[k][1] for k in (q[10], q[11]) if k >= 0)
                res.append([round((q[0] + q[2]) / 2, 1), round((q[1] + q[3]) / 2, 1), q[5], nom])
    return res


# --- Tout ensemble ----------------------------------------------------------------------------------------------

def webp(chemin, qualite):
    b = io.BytesIO()
    Image.open(chemin).convert("RGB").save(b, "WEBP", quality=qualite, method=6)
    return b.getvalue(), 0


def main():
    centre, sud, relief, ign, segments, peint, sortie = sys.argv[1:]
    c, s = plat.lire_centre(centre), plat.Sud(sud)
    pres = [c] + [s.lire("carres", k) for k in s.table["carres"]]
    r = pc.Relief(relief)
    V = Volumes(r)
    murs(V, pres)
    toits(V, pres)
    vol = V.octets()
    zone = s.zone()
    k = int(PAS_RELIEF / r.pas)
    grille = np.maximum(r.h[::k, ::k], 0.0).astype("<f2")
    segments = segments.split(",")
    lieux, rues, shops = noms_des_lieux(ign, zone), noms_des_rues(segments, zone), boutiques(pres)
    print("lieux", len(lieux), "rues", len(rues), "boutiques", len(shops), flush=True)
    images = {"ensemble": webp(os.path.join(peint, "ensemble.png"), 86)}
    for j in range(int(pc.HAUT / pc.CARREAU)):
        for i in range(int(pc.LARGE / pc.CARREAU)):
            images[f"{i}_{j}"] = webp(os.path.join(peint, f"carreau_{i}_{j}.png"), 78)
    tete = {"version": 1, "x0": pc.X0, "z0": pc.Z0, "large": pc.LARGE, "haut": pc.HAUT, "marge": pc.MARGE, "carreau": pc.CARREAU, "carre": COTE,
            "colonnes": grille.shape[1], "rangs": grille.shape[0], "pas": PAS_RELIEF}
    poids = poser_ville.ecrire_paquet(sortie, tete, {"image": images, "relief": {"": grille.tobytes()}, "volume": vol,
                                                     "noms": {"": poser_ville.en_json({"lieux": lieux, "rues": rues})}, "boutiques": {"": poser_ville.en_json({"boutiques": shops})}})
    print(poids, os.path.getsize(sortie), "sommets", sum(q["n"] for q in V.lots.values()), "triangles", sum(len(t) for q in V.lots.values() for t in q["t"]) // 3,
          "traits", sum(len(t) for q in V.lots.values() for t in q["l"]) // 2)


if __name__ == "__main__":
    main()
