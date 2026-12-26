"""Place les plaques de rue : aux carrefours, sur le mur d'angle quand il y en a un, sinon sur un poteau.

Utilisation :  python3 outils/plaques/fabriquer_plaques.py <centre à plat> <sud à plat>,<ouest à plat> <segments.json> [<segments.json> …] donnees/plaques.bin

La ville à plat : angers_centre.json, sud.bin et ouest.bin (voir outils/relief/plat.py). Les segments : les rues d'Overture Maps
(outils/telecharger_overture.py), dont les noms viennent d'OpenStreetMap (ODbL).
Rangé par carrés de 320 m, « i_j » depuis (-1440, 850) : [[numéro du nom, x, z, nx, nz, hauteur, poteau], …].
"""
import collections
import json
import math
import os
import re
import struct
import sys

import numpy as np
import shapely
import zstandard
from PIL import Image, ImageDraw
from shapely.geometry import LineString, Point, Polygon

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(ICI, "..", "relief"), os.path.join(ICI, "..")]
import etendue  # noqa: E402
import plat  # noqa: E402

LON0, LAT0 = -0.5560, 47.4705
MX, MZ = 111320 * math.cos(math.radians(LAT0)), 110950
X0, Z0, COTE = -1440.0, 850.0, 320
OUEST, NORD, EST, SUD = etendue.MONDE
RUES = {"residential", "tertiary", "secondary", "primary", "unclassified", "living_street", "pedestrian", "steps", "service", "footway"}
LARGEUR = {"primary": 11, "secondary": 9, "tertiary": 7.5, "residential": 6, "unclassified": 6, "living_street": 5, "pedestrian": 6}
FIN = 2                                                       # points par mètre du plan des sols
RIEN, ROUTE, TROTTOIR, MUR = 0, 1, 2, 3
CHAUSSEES = {0x707688, 0x8A8F9C, 0x4E5464, 0xBDB1A2, 0x7E7A80, 0xF4F1E8, 0xF0ECE2, 0xF7F4EC}


def lire_rues(fichiers):
    vus, rues = set(), []
    for f in fichiers:
        with open(f, encoding="utf-8") as h:
            for e in json.load(h):
                if e["id"] in vus or e["subtype"] != "road" or e["class"] not in RUES or not e.get("names") or not e["wkt"].startswith("LINESTRING"):
                    continue
                vus.add(e["id"])
                p = [tuple(map(float, q.split()[:2])) for q in re.search(r"\((.*)\)", e["wkt"]).group(1).split(",")]
                ligne = LineString([((a - LON0) * MX, -(b - LAT0) * MZ) for a, b in p])
                nom = e["names"]["primary"].replace("’", "'").strip()
                if re.search(r"parking|entrée|sortie|piste|voie verte|ligne ", nom, re.I) or not re.match(r"[A-ZÀ-Ý]", nom):
                    continue
                rues.append((nom, ligne, [(c["connector_id"], c["at"]) for c in e["connectors"] or []], e["class"]))
    return rues


def plan_des_sols(prismes):
    im = Image.new("L", (int(EST - OUEST) * FIN, int(SUD - NORD) * FIN), RIEN)
    d = ImageDraw.Draw(im)
    for p in sorted((p for p in prismes if p[0] in "se"), key=lambda p: p[3]) + [p for p in prismes if p[0] not in "se" and p[2] < 2.0]:
        q = [((x - OUEST) * FIN, (z - NORD) * FIN) for a in p[4] for x, z in zip(a[0::2], a[1::2])]
        genre = MUR if p[0] not in "s" else (ROUTE if p[1] in CHAUSSEES else TROTTOIR)
        for k in range(0, len(p[5]), 3):
            d.polygon((q[p[5][k]], q[p[5][k + 1]], q[p[5][k + 2]]), fill=genre)
    return np.asarray(im)


def main(centre, sud, *segments_et_sortie):
    *segments, sortie = segments_et_sortie
    prismes = list(plat.lire_centre(centre)["prismes"])
    s = plat.Sud(sud)
    for cle in s.table["carres"]:
        prismes += s.lire("carres", cle)["prismes"]
    sols = plan_des_sols(prismes)
    # Les murs qui touchent le sol et portent une façade.
    formes, bouts, normales, vitrines = [], [], [], []
    for p in prismes:
        if p[0] != "b" or p[2] > 0.5 or p[3] < 3.6:
            continue
        a = np.array(p[4][0], float).reshape(-1, 2)
        f = Polygon(a)
        if not f.is_valid or f.area < 12:
            continue
        formes.append(f)
        if f.exterior.is_ccw:
            a = a[::-1]
        b = np.roll(a, -1, 0)
        v = b - a
        l = np.hypot(v[:, 0], v[:, 1])
        for k in np.flatnonzero(l > 1.7):
            n = np.array([-v[k][1], v[k][0]]) / l[k]
            m = (a[k] + b[k]) / 2
            if f.contains(Point(m + n * 0.05)):
                n = -n
            bouts.append((a[k], b[k])); normales.append(n); vitrines.append((p[6] & 2) != 0)
    arbre_batis = shapely.STRtree(formes)
    lignes = [LineString(b) for b in bouts]
    arbre_murs = shapely.STRtree(lignes)
    libre = lambda q: len(arbre_batis.query(Point(q), predicate="intersects")) == 0
    rues = lire_rues(segments)
    carrefours = collections.defaultdict(set)
    for nom, _, joints, _ in rues:
        for c, _ in joints:
            carrefours[c].add(nom)
    poses, posees = [], []
    for nom, ligne, joints, classe in rues:
        for c, a in joints:
            if len(carrefours[c]) < 2:
                continue
            ou = a * ligne.length
            noeud = np.array(ligne.interpolate(ou).coords[0])
            if not (OUEST < noeud[0] < EST and NORD < noeud[1] < SUD):
                continue
            for sens in (1, -1):
                reste = ligne.length - ou if sens > 0 else ou
                if reste < 9:
                    continue
                plus = np.array(ligne.interpolate(ou + sens * min(16, reste)).coords[0])
                d = (plus - noeud) / max(np.linalg.norm(plus - noeud), 0.01)
                milieu = noeud + d * 9
                candidats = {1: [], -1: []}
                for k in arbre_murs.query(Point(milieu).buffer(19)):
                    p, q = bouts[k]
                    v = (q - p) / np.linalg.norm(q - p)
                    if abs(v @ d) < 0.85:
                        continue
                    if (p - noeud) @ d > (q - noeud) @ d:
                        p, q, v = q, p, -v
                    if (q - noeud) @ d < 4.5:
                        continue
                    # Le bout du mur le plus proche du carrefour, mais jamais en deçà de l'angle.
                    avance = max(0.95, 3.0 - (p - noeud) @ d)
                    if avance > np.linalg.norm(q - p) - 0.9:
                        continue
                    place = p + v * avance
                    n = normales[k]
                    r = place - noeud
                    ecart = r - d * (r @ d)
                    dist = np.linalg.norm(ecart)
                    if dist > 13 or n @ ecart > -0.8 * dist or not 2.5 < r @ d < 24:
                        continue
                    if not libre(place + n * 0.5) or not libre(place + n * 2.0):
                        continue
                    cote = 1 if ecart[0] * d[1] - ecart[1] * d[0] > 0 else -1
                    candidats[cote].append((r @ d + 0.4 * dist, tuple(place), tuple(n), vitrines[k]))
                trouve = False
                for cote in (1, -1):
                    if candidats[cote]:
                        _, place, n, vitrine = min(candidats[cote])
                        poses.append((nom, place, n, 3.72 if vitrine else 3.10, 0))
                        trouve = True
                if trouve or classe in ("footway", "steps", "service", "pedestrian"):
                    continue
                # Pas de mur : un poteau au bord du trottoir.
                t = np.array([-d[1], d[0]])
                demi = LARGEUR.get(classe, 6) / 2
                for loin in (6, 8, 10, 13):
                    for cote in (1, -1):
                        for w in np.arange(demi + 0.4, demi + 5, 0.5):
                            q = noeud + d * loin + t * cote * w
                            i, j = int((q[0] - OUEST) * FIN), int((q[1] - NORD) * FIN)
                            if 2 < i < sols.shape[1] - 3 and 2 < j < sols.shape[0] - 3 and (sols[j - 1:j + 2, i - 1:i + 2] == TROTTOIR).all() and libre(q):
                                poses.append((nom, tuple(q), tuple(t * -cote), 2.45, 1))
                                break
                        else:
                            continue
                        break
                    else:
                        continue
                    break
    # Les murs d'abord ; et jamais deux fois le même nom à moins de 14 m, ni deux plaques l'une sur l'autre.
    poses.sort(key=lambda p: (p[4], p[0], p[1]))
    cases = collections.defaultdict(list)
    for p in poses:
        c = (int(p[1][0] // 20), int(p[1][1] // 20))
        proches = [o for i in (-1, 0, 1) for j in (-1, 0, 1) for o in cases[c[0] + i, c[1] + j]]
        if any(math.dist(o[1], p[1]) < (14 if o[0] == p[0] else 1.9) for o in proches):
            continue
        cases[c].append(p)
        posees.append(p)
    noms = sorted({p[0] for p in posees})
    rang = {n: k for k, n in enumerate(noms)}
    carres = collections.defaultdict(list)
    for nom, q, n, h, poteau in posees:
        carres[f"{math.floor((q[0] - X0) / COTE)}_{math.floor((q[1] - Z0) / COTE)}"].append([rang[nom], round(float(q[0]), 2), round(float(q[1]), 2), round(float(n[0]), 3), round(float(n[1]), 3), h, poteau])
    presse = zstandard.ZstdCompressor(level=19)
    corps, table = bytearray(), {"x0": X0, "z0": Z0, "cote": COTE, "noms": noms, "carres": {}}
    for cle in sorted(carres):
        brut = json.dumps({"plaques": carres[cle]}, separators=(",", ":")).encode()
        petit = presse.compress(brut)
        table["carres"][cle] = [len(corps), len(petit), len(brut)]
        corps += petit
    t = json.dumps(table, ensure_ascii=False, separators=(",", ":")).encode()
    with open(sortie, "wb") as f:
        f.write(struct.pack("<I", len(t)) + t + corps)
    print(len(posees), "plaques, dont", sum(p[4] for p in posees), "sur poteau ;", len(noms), "rues ;", os.path.getsize(sortie), "octets")


if __name__ == "__main__":
    main(*sys.argv[1:])
