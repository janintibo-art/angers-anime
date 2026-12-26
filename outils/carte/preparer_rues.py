"""Les rues à pied, d'un carrefour à l'autre : ce que verifier_rues.gd va parcourir dans le jeu.

    python3 preparer_rues.py segments.json[,…] sortie.json

Une rue d'Overture traverse plusieurs carrefours (« connectors ») : on la coupe à chacun, puis tous les 70 m. Le fichier :
  noeuds : [x, z, sûr]            sûr : on y touche la terre ferme, ni pont ni tunnel
  aretes : [a, b, classe, nom, pont, [x, z, …]]
  noms   : les noms des rues
"""
import json
import math
import os
import sys

import numpy as np
import shapely
from shapely.ops import substring

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import etendue  # noqa: E402

MX, MZ = 111320 * math.cos(math.radians(47.4705)), 110950.0
# Toute la carte, à quatre mètres du bord.
ZONE = shapely.union_all([etendue.CENTRE.buffer(0.02, join_style="mitre")] + [etendue.boite_du_carre(*c) for c in etendue.SUD | etendue.OUEST]).buffer(-4.0, join_style="mitre")
# Combien coûte un mètre : on préfère les rues calmes et les passages à pied.
CLASSES = {"footway": 1.0, "pedestrian": 0.9, "living_street": 0.95, "path": 1.05, "residential": 1.0, "service": 1.1, "unclassified": 1.05, "tertiary": 1.05,
           "secondary": 1.12, "primary": 1.25, "steps": 1.15, "cycleway": 1.05, "track": 1.1, "bridleway": 1.1, "unknown": 1.15}
MORCEAU = 70.0


def liste(v):
    return json.loads(v) if isinstance(v, str) and v.startswith("[{\"") else (eval(v, {"__builtins__": {}}, {}) if isinstance(v, str) else (v or []))


def main():
    fichiers, sortie = sys.argv[1].split(","), sys.argv[2]
    noeuds, cles, aretes, noms, vus = [], {}, [], {}, set()

    def noeud(cle, x, z, sur):
        if cle not in cles:
            cles[cle] = len(noeuds)
            noeuds.append([round(x, 2), round(z, 2), 1])
        k = cles[cle]
        if not sur:
            noeuds[k][2] = 0
        return k

    for f in fichiers:
        with open(f, encoding="utf-8") as h:
            segments = json.load(h)
        for s in segments:
            if s["id"] in vus or s["subtype"] != "road" or s["class"] not in CLASSES or not s["wkt"].startswith("LINESTRING"):
                continue
            vus.add(s["id"])
            l = shapely.from_wkt(s["wkt"])
            p = shapely.get_coordinates(l)
            l = shapely.LineString(np.stack([(p[:, 0] + 0.556) * MX, -(p[:, 1] - 47.4705) * MZ], -1))
            if not l.intersects(ZONE) or l.length < 0.3:
                continue
            nom = (s.get("names") or {}).get("primary") if isinstance(s.get("names"), dict) else None
            nom = noms.setdefault((nom or "").replace("’", "'").strip(), len(noms))
            ponts = []
            for d in liste(s.get("road_flags")):
                if set(d.get("values") or []) & {"is_bridge", "is_tunnel", "is_covered"}:
                    a, b = d.get("between") or (0.0, 1.0)
                    ponts.append((a or 0.0, b or 1.0))
            coupes = {0.0: None, 1.0: None}
            for c in liste(s["connectors"]):
                coupes[min(max(float(c["at"]), 0.0), 1.0)] = c["connector_id"]
            places = sorted(coupes)
            for u, v in zip(places, places[1:]):
                d = (v - u) * l.length
                if d < 0.05:
                    if coupes[u] and coupes[v] and coupes[u] != coupes[v]:
                        # Deux carrefours au même endroit n'en font qu'un.
                        q = l.interpolate(u, normalized=True)
                        k = noeud(coupes[u], q.x, q.y, True)
                        cles.setdefault(coupes[v], k)
                    continue
                n = max(1, math.ceil(d / MORCEAU))
                bornes = [u + (v - u) * k / n for k in range(n + 1)]
                avant = None
                for k, w in enumerate(bornes):
                    q = l.interpolate(w, normalized=True)
                    cle = coupes[u] if k == 0 else (coupes[v] if k == n else None)
                    sur = not any(a - 1e-6 < w < b + 1e-6 for a, b in ponts)
                    ici = noeud(cle or f"{s['id']}@{w:.6f}", q.x, q.y, sur)
                    if k:
                        bout = substring(l, bornes[k - 1], w, normalized=True).simplify(0.25)
                        m = (bornes[k - 1] + w) / 2
                        pont = int(any(a < m < b for a, b in ponts))
                        if bout.geom_type == "LineString" and ici != avant and ZONE.contains(bout):
                            aretes.append([avant, ici, s["class"], nom, pont, [round(float(t), 2) for t in shapely.get_coordinates(bout).ravel()]])
                    avant = ici
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump({"noeuds": noeuds, "aretes": aretes, "noms": list(noms), "couts": CLASSES}, f, ensure_ascii=False, separators=(",", ":"))
    longueur = sum(shapely.LineString(np.array(a[5]).reshape(-1, 2)).length for a in aretes)
    print("noeuds", len(noeuds), "arêtes", len(aretes), "km", round(longueur / 1000), "sur pont", sum(a[4] for a in aretes), "noms", len(noms))


if __name__ == "__main__":
    main()
