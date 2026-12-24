"""Écrit donnees/dessous_plan.json : ce que le jeu sait du dessous sans regarder les murs. Par où passent les galeries, où
sont les regards et les salles, et leur contour, pour le plan qui se dessine dans le livre du roi.

python3 outils/dessous/plan.py <dossier des .sol>      (outils/blender/dessous.py les écrit)
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reseau  # noqa: E402

# Où est chaque plaque dans la ville : x, z, et la hauteur du pavé dessiné au-dessus du sol solide. Sur un trottoir ou une
# place, à plat, à l'écart des voitures et du tram, avec de quoi se tenir debout tout autour (cherché dans le jeu).
TAMPONS = {
    "academie": [-241.95, 264.36, 0.020],
    "baudriere": [72.40, -131.69, 0.039],
    "beaurepaire": [-325.12, -430.08, 0.020],
    "carmes": [-233.99, -346.26, 0.039],
    "freppel": [113.39, 46.20, 0.039],
    "gare": [-75.60, 574.69, -0.060],
    "laiterie": [-430.61, -516.76, 0.039],
    "marceau": [-245.00, 470.00, -0.020],
    "oisellerie": [155.12, -53.26, 0.039],
    "poissonnerie": [-13.80, -145.81, 0.039],
    "port": [-108.00, -214.00, -0.059],
    "ralliement": [270.40, -66.00, -0.019],
    "roi": [-164.61, 150.97, -0.020],
    "toussaint": [28.64, 98.10, 0.040],
}
# Le parasol de Régine s'ouvre du côté de la statue du roi, d'où l'on arrive.
STATUE = (-172.0, 146.0)

# Les salles qu'on traverse : le chemin d'une porte à l'autre, entre les meubles (x vers le fond, z à droite). Le fil d'or
# le suit. Celui du puits descend l'escalier : voir `escalier`.
PASSAGES = {
    "casemate": [(0.0, 0.0), (1.6, 0.2), (4.3, 1.1), (6.8, 1.6), (8.4, 1.6)],
    "cairn": [(0.0, 0.0), (2.6, 0.0), (4.4, 1.2), (6.0, 1.8), (7.6, 1.8), (9.2, 1.2), (11.0, 0.0), (13.6, 0.0)],
    "hublot": [(0.0, 0.0), (11.0, 0.0)],
    "thermes": [(0.0, 0.0), (1.7, 0.7), (3.0, 1.1), (8.4, 1.2), (11.0, 1.4)],
    "necropole": [(0.0, 0.0), (6.0, 0.10), (7.5, 0.28), (9.0, 0.10), (15.0, 0.0)],
    "halte": [(0.0, 0.0), (2.4, -0.4), (4.2, -0.7), (7.6, -0.7), (10.4, -1.5)],
    "recette": [(13.4, -1.5), (10.4, -1.2), (7.6, -0.7), (4.2, -0.7), (2.4, -0.4), (0.0, 0.0)],
}

# La grande chambre n'est pas un couloir : on y va d'un endroit à l'autre par une toile de points (x vers le fond, la hauteur,
# z à droite) et de liens. « portes » : le point où débouche chaque galerie. Par l'escalier, la barque et le fil, tout se tient.
TOILE = {
    "points": {
        "haut": (0.0, 0.0, 0.0), "coeur": (4.0, 0.0, -1.2), "comptes": (4.9, 0.0, -7.9), "treuil": (8.4, 0.0, -2.0), "avant_fil": (12.3, 0.0, -1.7), "fil": (13.0, 0.0, -3.9),
        "chemin": (11.4, 0.0, -16.0), "coude": (14.2, 0.0, -17.6), "tunnel": (21.8, 0.0, -17.55), "virage": (27.4, 0.0, -17.0), "chaire": (33.0, 0.0, -15.15),
        "claies": (5.6, 0.0, 4.4), "billot": (6.5, 0.0, 9.3), "voie": (10.8, 0.0, 4.4), "potence": (13.2, 0.0, 6.7), "bassicot": (13.9, 0.0, 8.4), "large": (10.7, 0.0, 10.4), "marches": (12.4, 0.0, 16.3),
        "v0": (15.4, 0.0, 16.3), "v1": (31.8, -10.25, 16.3), "p1": (32.6, -10.25, 15.25), "v1b": (31.8, -10.25, 14.2), "v2": (15.4, -20.5, 14.2), "p2": (14.6, -20.5, 15.25), "v2b": (15.4, -20.5, 16.3),
        "v3": (31.8, -30.75, 16.3), "p3": (32.6, -30.75, 15.25), "v3b": (31.8, -30.75, 14.2), "v4": (15.4, -41.0, 14.2), "v5": (14.5, -41.2, 14.1),
        "pied": (14.8, -41.2, 11.6), "quai": (16.2, -41.2, 7.6), "barque": (17.9, -41.2, 2.0),
        "en_face": (60.7, -41.2, 2.0), "arche": (63.4, -41.2, -2.4), "bas": (66.0, -41.2, -4.0),
        "pilier": (45.95, 0.0, -2.95), "cabane": (46.14, 0.0, -1.66),
    },
    "liens": ["haut coeur", "coeur comptes", "coeur treuil", "treuil avant_fil", "avant_fil fil", "comptes chemin", "chemin coude", "coude tunnel", "tunnel virage", "virage chaire", "coeur claies", "claies billot",
              "claies voie", "avant_fil voie", "voie potence", "potence bassicot", "voie large", "billot large", "large marches", "marches v0", "v0 v1", "v1 p1", "p1 v1b", "v1b v2", "v2 p2", "p2 v2b", "v2b v3", "v3 p3", "p3 v3b", "v3b v4",
              "v4 v5", "v5 pied", "pied quai", "quai barque", "barque en_face", "en_face arche", "arche bas", "fil pilier", "pilier cabane"],
    "portes": {"g_fond": "haut", "g_vieux": "bas"},
}


def escalier():
    """Le puits du Bout-du-Monde : de la porte du haut à celle du bas par les deux tours et demi de marches, puis du bas des
    marches à la vanne, en contournant l'eau. Les mêmes mesures que `puits` dans outils/blender/souterrains.py."""
    haut, r, a, b, palier = 23.4, 4.65, math.atan2(5.4, -0.8), math.atan2(-3.78, 3.86), 0.36
    tour = (b - a) % math.tau + 2 * math.tau - 2 * palier
    pt = lambda angle, y, q=r: (q * math.cos(angle), y, q * math.sin(angle))
    descente = [(-0.8, haut, 5.4), pt(a, haut)] + [pt(a + palier + tour * k / 60, haut * (1 - k / 60)) for k in range(61)] + [pt(b, 0.0), (3.86, 0.0, -3.78)]
    return descente, [pt(b + 2.62 * k / 9, 0.0, 4.2) for k in range(1, 10)]


def simplifier(p, ecart=0.06):
    """Douglas et Peucker, en trois dimensions."""
    if len(p) < 3:
        return p
    a, b = p[0], p[-1]
    d = b - a
    t = np.clip(((p - a) @ d) / max(d @ d, 1e-9), 0, 1)
    e = np.linalg.norm(p - a - t[:, None] * d, axis=1)
    k = int(e.argmax())
    if e[k] < ecart:
        return np.array([a, b])
    return np.concatenate([simplifier(p[:k + 1], ecart)[:-1], simplifier(p[k:], ecart)])


def enveloppe(q):
    """Le contour convexe d'un nuage de points."""
    q = sorted(set(map(tuple, np.round(q, 2))))
    if len(q) < 3:
        return q

    def moitie(l):
        r = []
        for p in l:
            while len(r) > 1 and (r[-1][0] - r[-2][0]) * (p[1] - r[-2][1]) - (r[-1][1] - r[-2][1]) * (p[0] - r[-2][0]) <= 0:
                r.pop()
            r.append(p)
        return r
    return moitie(q)[:-1] + moitie(q[::-1])[:-1]


def contour(dossier, nom, origine):
    """Ce que la salle occupe, vu d'en haut : l'enveloppe de ses sols, dans le repère de la ville."""
    t = np.fromfile(os.path.join(dossier, "s_%s.sol" % nom), "<f4").reshape(-1, 3, 3).astype(float)
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    plats = np.abs(n[:, 1]) > 0.8 * np.linalg.norm(n, axis=1)
    p = t[plats].reshape(-1, 3)
    return [[round(x + origine[0], 1), round(z + origine[1], 1)] for x, z in enveloppe(p[:, [0, 2]])]


def main():
    dossier = sys.argv[1]
    traces = reseau.tout()
    galeries, angles = {}, {n: [] for n in reseau.NOEUDS}
    for a in reseau.ARETES:
        nom, de, vers, sorte, _, rue = a
        p, s = traces[nom]
        galeries[nom] = {"de": de.split(".")[0], "vers": vers.split(".")[0], "sorte": sorte, "rue": rue, "points": [[round(float(k), 2) for k in q] for q in simplifier(p)]}
        for bout, sens in ((de, 1), (vers, -1)):
            if bout in reseau.NOEUDS:
                x, z, _, r, _ = reseau.NOEUDS[bout]
                d = s if sens > 0 else s[-1] - s
                q = p[np.argmin(np.abs(d - (r + 1.5)))]
                angles[bout].append([round(math.degrees(math.atan2(q[2] - z, q[0] - x)) % 360, 1), nom])
    regards = {n: {"x": x, "y": y, "z": z, "rayon": r, "nom": nom, "portes": sorted(angles[n]), "tampon": TAMPONS[n]} for n, (x, z, y, r, nom) in reseau.NOEUDS.items()}
    vers = np.array(STATUE) - TAMPONS["roi"][:2]
    regards["roi"]["vers"] = [round(float(k), 3) for k in vers / np.linalg.norm(vers)]
    salles = {}
    for n, ((x, z, y), axe, portes) in reseau.SALLES.items():
        k = math.hypot(*axe)
        ax, az = axe[0] / k, axe[1] / k
        salles[n] = {"x": x, "y": y, "z": z, "axe": [round(ax, 4), round(az, 4)], "contour": contour(dossier, n, (x, z))}
        monde = lambda l: [[round(x + u * ax - w * az, 2), round(y + h, 2), round(z + u * az + w * ax, 2)] for u, h, w in l]
        if n == "puits":
            descente, vanne = escalier()
            salles[n]["passage"], salles[n]["vers_la_vanne"] = monde(descente), monde(vanne)
        elif n in PASSAGES:
            salles[n]["passage"] = monde([(u, 0.0, w) for u, w in PASSAGES[n]])
        elif n == "chambre":
            noms = list(TOILE["points"])
            salles[n]["toile"] = {"points": monde(TOILE["points"].values()), "liens": [[noms.index(k) for k in l.split()] for l in TOILE["liens"]], "portes": {g: noms.index(k) for g, k in TOILE["portes"].items()}}
    res = {"_": "Fabriqué par outils/dessous/plan.py. Les hauteurs sont au-dessus de la Maine.", "galeries": galeries, "regards": regards, "salles": salles}
    ou = os.path.join(reseau.DONNEES, "dessous_plan.json")
    json.dump(res, open(ou, "w"), ensure_ascii=False, separators=(",", ":"))
    print("%d galeries, %d regards, %d salles, %d ko" % (len(galeries), len(regards), len(salles), os.path.getsize(ou) // 1024))


if __name__ == "__main__":
    main()
