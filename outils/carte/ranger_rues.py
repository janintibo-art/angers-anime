"""Réunit ce que verifier_rues.gd a parcouru et l'écrit pour le jeu (scripts/chemin.gd).

    python3 ranger_rues.py rues.json trace_0.json,trace_1.json,… donnees/rues.bin

Ne restent que les rues reliées entre elles : on peut aller à pied de n'importe laquelle à n'importe quelle autre.
  noeuds  : x, y, z en flottants
  aretes  : deux nœuds, le nom de la rue, le premier point, le nombre de points (entiers)
  points  : le tracé, compté depuis le premier nœud, par pas de 5 cm (2 cm en hauteur), sur deux octets
Dépendances : pip install numpy zstandard shapely
"""
import json
import os
import sys

import numpy as np
import shapely

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "relief"))
import poser_ville  # noqa: E402

FINESSE = np.array([20.0, 50.0, 20.0])


def simplifier(t):
    """Un tracé allégé : à 15 cm près dans le plan, 8 cm en hauteur."""
    if len(t) < 3:
        return t
    garde, pile = {0, len(t) - 1}, [(0, len(t) - 1)]
    while pile:
        a, b = pile.pop()
        if b - a < 2:
            continue
        d = t[b] - t[a]
        l = np.hypot(d[0], d[2])
        m = t[a + 1:b]
        u = np.clip(((m[:, 0] - t[a, 0]) * d[0] + (m[:, 2] - t[a, 2]) * d[2]) / max(l * l, 1e-9), 0, 1)
        p = t[a] + u[:, None] * d
        e = np.maximum(np.hypot(m[:, 0] - p[:, 0], m[:, 2] - p[:, 2]) / 0.15, np.abs(m[:, 1] - p[:, 1]) / 0.08)
        k = int(e.argmax())
        if e[k] > 1:
            garde.add(a + 1 + k)
            pile += [(a, a + 1 + k), (a + 1 + k, b)]
    return t[sorted(garde)]


def main():
    lu = json.load(open(sys.argv[1], encoding="utf-8"))
    noeuds, traces = {}, {}
    for f in sys.argv[2].split(","):
        d = json.load(open(f, encoding="utf-8"))
        for k, p in d["noeuds"].items():
            noeuds.setdefault(int(k), np.array(p))
        for k, t in d["traces"].items():
            traces[int(k)] = np.array(t).reshape(-1, 3)
    liens = {}
    for k, t in traces.items():
        a, b = lu["aretes"][k][:2]
        # Deux bandes ont pu poser le même carrefour à deux places voisines : le tracé rejoint celle qu'on garde.
        t[0], t[-1] = noeuds[a], noeuds[b]
        liens[k] = [a, b, lu["aretes"][k][3], t]
    # Le plus grand morceau d'un seul tenant.
    voisins = {}
    for k, (a, b, _, _) in liens.items():
        voisins.setdefault(a, set()).add(k)
        voisins.setdefault(b, set()).add(k)
    vus, mieux = set(), set()
    for d in voisins:
        if d in vus:
            continue
        lot, pile = {d}, [d]
        while pile:
            n = pile.pop()
            for k in voisins[n]:
                for m in liens[k][:2]:
                    if m not in lot:
                        lot.add(m)
                        pile.append(m)
        vus |= lot
        if len(lot) > len(mieux):
            mieux = lot
    print("nœuds", len(noeuds), "reliés", len(mieux), "tronçons", len(liens))
    liens = {k: v for k, v in liens.items() if v[0] in mieux}
    # Un passage obligé sans carrefour : les deux tronçons n'en font qu'un.
    voisins = {}
    for k, v in liens.items():
        voisins.setdefault(v[0], []).append(k)
        voisins.setdefault(v[1], []).append(k)
    for n in list(voisins):
        l = voisins[n]
        if len(l) != 2 or l[0] == l[1]:
            continue
        u, v = liens[l[0]], liens[l[1]]
        if u[2] != v[2] or len(u[3]) + len(v[3]) > 260:
            continue
        a, b = (u[1] if u[0] == n else u[0]), (v[1] if v[0] == n else v[0])
        if a == b:
            continue
        t = np.concatenate([u[3] if u[1] == n else u[3][::-1], (v[3] if v[0] == n else v[3][::-1])[1:]])
        liens[l[0]] = [a, b, u[2], t]
        del liens[l[1]]
        voisins[b] = [l[0] if k == l[1] else k for k in voisins[b]]
        del voisins[n]
    ordre = {n: i for i, n in enumerate(sorted(voisins))}
    pts, aretes, nb = [], [], 0
    noms_vus = {}
    longueur = 0.0
    for a, b, nom, t in liens.values():
        longueur += float(np.hypot(*np.diff(t[:, [0, 2]], axis=0).T).sum())
        s = simplifier(t)
        q = np.round((s - s[0]) * FINESSE)
        if np.abs(q).max() > 32000:
            print("trop long :", a, b)
            continue
        aretes.append([ordre[a], ordre[b], noms_vus.setdefault(nom, len(noms_vus)), nb, len(s)])
        pts.append(q)
        nb += len(s)
    n = np.array([noeuds[k] for k in sorted(voisins)], "<f4")
    noms = [lu["noms"][k] for k in noms_vus]
    poids = poser_ville.ecrire_paquet(sys.argv[3], {"version": 1, "nombre": len(n), "troncons": len(aretes), "noms_": noms},
                                      {"noeuds": {"": n.tobytes()}, "aretes": {"": np.array(aretes, "<i4").tobytes()}, "points": {"": np.concatenate(pts).astype("<i2").tobytes()}})
    print("carrefours", len(n), "tronçons", len(aretes), "points", nb, "km", round(longueur / 1000), poids, os.path.getsize(sys.argv[3]))
    # Ce qui n'est pas relié, pour savoir où regarder.
    perdus = [k for k in range(len(lu["aretes"])) if k not in traces]
    l = sum(shapely.LineString(np.array(lu["aretes"][k][5]).reshape(-1, 2)).length for k in perdus)
    print("fermés", len(perdus), "soit", round(l / 1000, 1), "km")


if __name__ == "__main__":
    main()
