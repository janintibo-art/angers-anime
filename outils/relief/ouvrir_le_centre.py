"""Ouvre le bord du centre là où un nouveau morceau de carte le touche (v56 : l'ouest, du parc Balzac à la Maine).

Utilisation :  ANGERS_ZONE=ouest python3 ouvrir_le_centre.py angers_centre.json maisons.pkl reseau.json trajets.json terrain.npz centre_sortie.json
  angers_centre.json : le centre déjà posé sur le relief (ou à plat, pour les pelouses, les plaques et la carte du livre) ; maisons.pkl : les bâtiments du nouveau morceau (fabriquer_sud.py --garder)
  reseau.json, trajets.json : equiper_sud.py et exporter_trajets.gd ; terrain.npz : fabriquer_terrain.py

Le mur invisible du bord s'en va : le nouveau morceau connaît tous ceux qui restent (« bords »). Les bâtiments que le bord coupait
en deux aussi, le nouveau morceau les bâtit entiers. Ce qui gênerait un nouveau trajet de taxi quitte la chaussée. Les lieux du
nouveau morceau rejoignent la liste des lieux de la carte. Relancer l'outil sur sa propre sortie ne change rien.
"""
import json
import os
import pickle
import sys

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.strtree import STRtree

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI, os.path.join(ICI, ".."), os.path.join(ICI, "..", "transports"), os.path.join(ICI, "..", "ign")]
import equiper_sud as es  # noqa: E402
import etendue  # noqa: E402
import rtin  # noqa: E402
from etendre_reseau import STATIONS_DE_L_OUEST as LES_NEUVES  # noqa: E402

# Nom, x, z, hauteur de l'étiquette au-dessus du sol. Les noms sont ceux de la carte.
LIEUX = {
    "ouest": [
        ["Parc Balzac", -1290, 215, 8], ["Promenade Yolande d'Aragon", -1090, 160, 6], ["Lac de Maine", -2700, 1210, 6], ["Couvent de la Baumette", -2371, 2185, 22],
        ["Manoir de Chanzé", -2448, 2237, 12], ["Manoir de Belligan", -2463, 3510, 14],
    ],
}


def forme(p):
    return Polygon(list(zip(p[4][0][0::2], p[4][0][1::2]))).buffer(0)


def main():
    centre, maisons, reseau, trajets, terrain, sortie = sys.argv[1:7]
    with open(centre, encoding="utf-8") as f:
        ville = json.load(f)
    # 1. Les murs invisibles du bord : ouest.bin donne maintenant ceux de toute la carte.
    x0, z0, x1, z1 = etendue.CENTRE.bounds
    avant = len(ville["prismes"])

    def au_bord(p):
        if p[0] != "x" or not (p[3] == 60 or p[3] == 90):
            return False
        a, b, c, d = forme(p).bounds
        return min(c - a, d - b) < 2.1 and (c < x0 + 0.1 or a > x1 - 0.1 or d < z0 + 0.1)

    ville["prismes"] = [p for p in ville["prismes"] if not au_bord(p)]
    print("murs invisibles retirés :", avant - len(ville["prismes"]))
    # 2. Les bâtiments coupés en deux.
    region = etendue.region(etendue.ICI["carres"])
    with open(maisons, "rb") as f:
        coupes = [m["g"].intersection(etendue.CENTRE).buffer(0.7) for m in pickle.load(f)
                  if m["g"].intersects(region) and m["g"].intersection(etendue.CENTRE).area > 0.3]
    gardes, retires = [], []
    for p in ville["prismes"]:
        q = forme(p) if p[0] == "b" and p[3] > 1.8 else None
        (retires if q is not None and any(q.intersection(g).area > 0.9 * q.area for g in coupes if g.intersects(q)) else gardes).append(p)
    ville["prismes"] = gardes
    dedans = lambda x, z: any(g.contains(Point(x, z)) for g in coupes)
    combien = {"murs": len(retires)}
    for cle, ou in (("toits", lambda t: (sum(t[3][0::2]) / 4, sum(t[3][1::2]) / 4)), ("toitures", lambda t: (sum(t[4][0:3 * t[3]:3]) / t[3], sum(t[4][1:3 * t[3]:3]) / t[3])),
                    ("cheminees", lambda c: (c[0], c[1]))):
        reste = [o for o in ville.get(cle, []) if not dedans(*ou(o))]
        combien[cle] = len(ville.get(cle, [])) - len(reste)
        ville[cle] = reste
    print("bâtiments à cheval sur le bord :", len(coupes), "; pièces retirées du centre :", combien)
    # 3. La route des nouveaux taxis.
    with open(reseau, encoding="utf-8") as f:
        connues = {t[0] for t in json.load(f)["taxis"]} - {t[0] for t in LES_NEUVES}
    with open(trajets, encoding="utf-8") as f:
        courses = [c for c in json.load(f)["courses"] if not (c[0] in connues and c[1] in connues)]
    passages = es.balayages({"bus": [], "bus_sud": [], "courses": courses}, [])
    retires, murs = {}, []
    prismes = ville["prismes"]
    ville["prismes"] = []                                # les murets restent : une voiture les frôle, sans plus
    es.degager(ville, "centre", passages, STRtree(passages), retires, murs)
    ville["prismes"] = prismes
    print("retirés de la route :", retires)
    # 4. Les lieux.
    d = np.load(terrain)
    connus = {r[0] for r in ville["reperes"]}
    for nom, x, z, haut in LIEUX[etendue.ZONE]:
        if nom not in connus:
            sol = float(rtin.lire(d["h"].astype(float), float(d["x0"]), float(d["z0"]), float(d["pas"]), [x], [z])[0])
            ville["reperes"].append([nom, x, z, round(haut + sol, 2)])
    if etendue.ZONE not in ville["secteurs"]:
        ville["secteurs"].append(etendue.ZONE)
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump(ville, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
