#!/usr/bin/env python3
"""Donne une place à ceux qui tiennent boutique : devant une vraie devanture de leur métier, la plus proche du quartier
que dit leur fiche (« poste metier fromager lices », outils/gens/textes), à côté de la porte, dos à la vitrine.

    python3 outils/gens/poser_postes.py [--voir] [id=rang …]

Écrit outils/gens/postes.json : {habitant: {"x", "z", "angle"}}, que compiler.py lit. « angle » est le tour du
personnage (rotation.y) quand il regarde la rue. Une devanture mal placée (porte cochère, pente, arbre) se saute en
donnant son rang parmi les plus proches : « caviste=1 » prend la deuxième. --voir liste les cinq premières de chacun.
Les choix à garder se notent dans CHOIX, ci-dessous, pour que le fichier se refasse tout seul.
"""
import json
import math
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
PROJET = os.path.dirname(os.path.dirname(ICI))
sys.path.insert(0, ICI)
import compiler      # noqa: E402

# Du mur au commerçant, et de la porte au commerçant (mètres).
RECUL = 0.95
A_COTE = 1.25
# Les devantures qu'il a fallu sauter, vues sur place : {habitant: rang parmi les plus proches}.
CHOIX = {}


def dedans(poly, x, z):
    n, oui = len(poly) // 2, False
    for i in range(n):
        x1, z1, x2, z2 = poly[2 * i], poly[2 * i + 1], poly[(2 * i + 2) % (2 * n)], poly[(2 * i + 3) % (2 * n)]
        if (z1 > z) != (z2 > z) and x < x1 + (z - z1) * (x2 - x1) / (z2 - z1):
            oui = not oui
    return oui


def main():
    ville = json.load(open(os.path.join(PROJET, "donnees", "angers_centre.json"), encoding="utf-8"))
    metiers = json.load(open(os.path.join(PROJET, "donnees", "enseignes.json"), encoding="utf-8"))["metiers"]
    gens = {}
    import glob
    for chemin in sorted(glob.glob(os.path.join(ICI, "textes", "*.txt"))):
        compiler.lire(chemin, gens)
    choix = dict(CHOIX)
    for a in sys.argv[1:]:
        if "=" in a:
            choix[a.split("=")[0]] = int(a.split("=")[1])
    prismes = ville["prismes"]
    boites = []
    for p in prismes:
        c = p[4][0] if p[4] else []
        boites.append((min(c[0::2]), max(c[0::2]), min(c[1::2]), max(c[1::2])) if c else None)
    places = {}
    for g in gens.values():
        p = g.get("poste")
        if not p or "metier" not in p:
            continue
        metier = metiers.index(p["metier"])
        cx, cz = compiler.LIEUX[p["pres"]][:2]
        candidats = []
        for i, pr in enumerate(prismes):
            for v in (pr[10] if len(pr) > 10 else []):
                xa, za, xb, zb, genre = v[0], v[1], v[2], v[3], v[4]
                large = math.hypot(xb - xa, zb - za)
                if v[5] != metier or genre > 3 or large < 2.8:
                    continue
                dx, dz = (zb - za) / large, (xa - xb) / large            # vers la rue, comme dans scripts/vitrines.gd
                pilier = 0.24 if genre == 0 else (0.0 if genre == 3 else 0.08)
                porte = pilier + 0.58 + (large - 2 * pilier - 1.16) * v[8] * 0.25      # depuis b, la gauche vue de la rue
                # À côté de la porte, du côté où la vitrine est la plus large.
                s = porte + A_COTE if large - porte > porte else porte - A_COTE
                s = min(max(s, 0.6), large - 0.6)
                x = xb + (xa - xb) / large * s + dx * RECUL
                z = zb + (za - zb) / large * s + dz * RECUL
                # Pas dans un mur : ni le sien (cour, renfoncement), ni celui d'en face.
                if any(b and b[0] - 0.3 <= x <= b[1] + 0.3 and b[2] - 0.3 <= z <= b[3] + 0.3 and dedans(q[4][0], x, z) for q, b in zip(prismes, boites)):
                    continue
                candidats.append((math.hypot(x - cx, z - cz), round(x, 2), round(z, 2), round(math.atan2(-dx, -dz), 3), i, round(large, 1)))
        candidats.sort()
        if "--voir" in sys.argv:
            print(g["id"], p["metier"], p["pres"], [(round(c[0]), c[1], c[2], c[5]) for c in candidats[:5]])
        if not candidats:
            print("PERSONNE ne vend de « %s » : %s reste sans place" % (p["metier"], g["id"]))
            continue
        c = candidats[min(choix.get(g["id"], 0), len(candidats) - 1)]
        places[g["id"]] = {"x": c[1], "z": c[2], "angle": c[3]}
    with open(os.path.join(ICI, "postes.json"), "w", encoding="utf-8") as f:
        json.dump(places, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    print("%d commerçants ont leur place" % len(places))


if __name__ == "__main__":
    main()
