#!/usr/bin/env python3
"""Les maisons abandonnées d'Angers, et tout ce qui se dit dans les squats du roi : fabrique donnees/squats.json.

    python3 outils/squats/squats.py .          (depuis le dossier du projet ; demande numpy, zstandard)

Chaque maison est un volume de la ville, retrouvé par le milieu du mur de sa porte (`ou`). Rien ici ne dit qu'une vraie
maison est vide : le jeu l'a décidé tout seul, comme il invente ses commerces. scripts/masures.gd l'habille de planches,
scripts/squats.gd l'ouvre.
"""
import json, math, os, struct, sys
import zstandard
from textes_objets import CARTONS, OBJETS
from textes_squats import COMMUNS, DEDANS, MASURES, NIVEAUX

ICI = sys.argv[1] if len(sys.argv) > 1 else "."
DONNEES = os.path.join(ICI, "donnees")


def volumes():
    """Tous les volumes de la ville : le centre, puis les carrés du sud (scripts/paquet.gd dit comment ils sont rangés)."""
    for p in json.load(open(os.path.join(DONNEES, "angers_centre.json"), encoding="utf-8"))["prismes"]:
        yield p
    o = open(os.path.join(DONNEES, "sud.bin"), "rb").read()
    n = struct.unpack("<I", o[:4])[0]
    table = json.loads(o[4:4 + n])
    for debut, taille, brut in table["carres"].values():
        d = json.loads(zstandard.ZstdDecompressor().decompress(o[4 + n + debut:4 + n + debut + taille], max_output_size=brut))
        for p in d["prismes"]:
            yield p


def murs(p):
    a = p[4][0]
    pts = [(a[i], a[i + 1]) for i in range(0, len(a), 2)]
    return [(pts[k], pts[(k + 1) % len(pts)]) for k in range(len(pts))]


def chercher():
    reste = dict(MASURES)
    trouvees = {}
    for p in volumes():
        if p[0] != "b" or len(p) < 10 or isinstance(p[9], list) or not int(p[6]) & 1 or len(p[4]) != 1:
            continue
        x, z = p[4][0][0], p[4][0][1]
        for nom, m in list(reste.items()):
            if abs(x - m["ou"][0]) > 40 or abs(z - m["ou"][1]) > 40:
                continue
            for k, (a, b) in enumerate(murs(p)):
                if math.dist(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), m["ou"]) < 0.3:
                    trouvees[nom] = (p, k)
                    del reste[nom]
                    break
    assert not reste, f"maisons introuvables : {list(reste)}"
    return trouvees


def fiche(nom, p, k):
    m = MASURES[nom]
    a, b = murs(p)[k]
    long = math.dist(a, b)
    d = ((b[0] - a[0]) / long, (b[1] - a[1]) / long)
    n = (d[1], -d[0])
    travees = max(math.floor(long / 2.9 + 0.5), 1)
    assert len(m["rez"]) == travees, f"{nom} : {travees} travées, {len(m['rez'])} décrites"
    # Les travées se lisent de gauche à droite, vues de la rue : de b vers a.
    porte = m["rez"].index("porte")
    cellule = long / travees
    q = (b[0] - d[0] * cellule * (porte + 0.5), b[1] - d[1] * cellule * (porte + 0.5))
    famille = int(p[7])
    r = {c: v for c, v in m.items() if c != "ou"}
    r.update({
        "x": round(q[0], 2), "z": round(q[1], 2), "nx": round(n[0], 4), "nz": round(n[1], 4), "porte": porte, "mur": k,
        "contour": [round(v, 2) for v in p[4][0]], "cotes": [int(c) for c in p[8]], "pose": p[9], "haut": p[3],
        "famille": famille % 8, "epoque": famille // 8, "graine": abs(int(p[4][0][0] * 7.0 + p[4][0][1] * 13.0)) % 500, "couleur": int(p[1]),
    })
    return r


def verifier(d):
    """Le français du jeu : apostrophes droites, pas d'espace insécable, et rien qui soit écrit deux fois."""
    vues = set()

    def lire(o):
        if isinstance(o, str):
            assert "\u2019" not in o and "\u00a0" not in o, o
            if len(o) > 24:
                assert o not in vues, f"écrit deux fois : {o}"
                vues.add(o)
        elif isinstance(o, (dict, list)):
            for v in (o.values() if isinstance(o, dict) else o):
                lire(v)
    lire(d)
    for nom, o in d["objets"].items():
        assert len(o["mots"]) >= 3, nom
        assert "'" not in o.get("verbe", "").replace("s'", ""), nom
        assert o["pose"] in ("sol", "tapis", "table", "mur", "plafond") and o["porte"] in ("tete", "chapeau", "bras", "dos", "crosse", "pousse"), nom


def main():
    sortie = {"masures": {nom: fiche(nom, p, k) for nom, (p, k) in chercher().items()}}
    sortie["masures"] = {nom: sortie["masures"][nom] for nom in MASURES}
    for nom, d in DEDANS.items():
        # « René : « … » » : la forme que lisent sons.gd et fabriquer_voix.py. Le nom reste celui de la maison.
        d = {("nom_curio" if c == "nom" else c): v for c, v in d.items()}
        sortie["masures"][nom].update({**d, "visite": ["René : « %s »" % t for t in d["visite"]]})
    sortie["objets"] = {nom: {**o, "trouve": "René : « %s »" % o["trouve"]} for nom, o in OBJETS.items()}
    sortie.update({"cartons": CARTONS, "niveaux": NIVEAUX, "communs": COMMUNS})
    verifier(sortie)
    with open(os.path.join(DONNEES, "squats.json"), "w", encoding="utf-8") as f:
        json.dump(sortie, f, ensure_ascii=False, separators=(",", ":"))
    for nom, m in sortie["masures"].items():
        print(f"{nom:10} porte ({m['x']}, {m['z']}) murs {len(m['cotes'])} graine {m['graine']}")
    print(len(sortie["objets"]), "objets,", len(CARTONS), "cartons")


if __name__ == "__main__":
    main()
